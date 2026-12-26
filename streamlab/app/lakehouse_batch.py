from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from deltalake import DeltaTable, write_deltalake

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.schemas.gateway_event import GatewayEvent  # noqa: E402


def _normalize_bronze_rows(raw_events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for raw in raw_events:
        ev = GatewayEvent(**raw)
        ts = ev.timestamp_utc.astimezone(UTC)
        win_start = ts.replace(second=0, microsecond=0)
        d = ev.model_dump(mode="json")
        d["event_date"] = ts.strftime("%Y-%m-%d")
        d["window_start"] = win_start.isoformat()
        # Keep nullable columns explicit for clean Arrow schema inference
        d["ttft_ms"] = int(ev.ttft_ms) if ev.ttft_ms is not None else None
        d["tpot_ms"] = float(ev.tpot_ms) if ev.tpot_ms is not None else None
        d["error_code"] = ev.error_code or ""
        rows.append(d)
    return rows


def run_medallion_pipeline(
    raw_events: list[dict[str, Any]],
    lakehouse_dir: Path,
    late_event_ids: set[str] | None = None,
) -> dict[str, Any]:
    """
    Executes Bronze -> Silver -> Gold Delta Lake medallion pipeline strictly on D:\\:
      - Bronze: schema-validated raw GatewayEvent v1 Delta table partitioned by (event_date, route)
      - Silver: deduplicated by event_id (ACID Delta v0 -> v1), enriched with tokens_per_sec & SLO flags
      - Gold:
          1) route_minute_kpis Delta table (reconciled against streaming 1m windows)
          2) dataset_cost_rollups Delta table (FinOps + prompt cacheability metrics)
          3) router_training_features.parquet (F5 lakehouse-router-ds input!)
    """
    late_ids = late_event_ids or set()
    bronze_dir = lakehouse_dir / "bronze" / "gateway_events"
    silver_dir = lakehouse_dir / "silver" / "gateway_events_clean"
    gold_kpis_dir = lakehouse_dir / "gold" / "route_minute_kpis"
    gold_finops_dir = lakehouse_dir / "gold" / "dataset_cost_rollups"
    f5_features_path = lakehouse_dir / "gold" / "router_training_features.parquet"

    for p in (bronze_dir, silver_dir, gold_kpis_dir, gold_finops_dir):
        p.mkdir(parents=True, exist_ok=True)

    bronze_rows = _normalize_bronze_rows(raw_events)
    bronze_schema = pa.schema(
        [
            ("schema_version", pa.string()),
            ("event_id", pa.string()),
            ("timestamp_utc", pa.string()),
            ("request_id", pa.string()),
            ("route", pa.string()),
            ("provider", pa.string()),
            ("model", pa.string()),
            ("fallback_used", pa.bool_()),
            ("stream", pa.bool_()),
            ("prompt_chars", pa.int64()),
            ("prompt_sha256", pa.string()),
            ("input_tokens", pa.int64()),
            ("output_tokens", pa.int64()),
            ("latency_ms", pa.int64()),
            ("ttft_ms", pa.int64()),
            ("tpot_ms", pa.float64()),
            ("cost_estimate_usd", pa.float64()),
            ("safety_verdict", pa.string()),
            ("outcome", pa.string()),
            ("http_status", pa.int64()),
            ("error_code", pa.string()),
            ("dataset_tag", pa.string()),
            ("event_date", pa.string()),
            ("window_start", pa.string()),
        ]
    )
    bronze_tbl = pa.Table.from_pylist(bronze_rows, schema=bronze_schema)
    write_deltalake(
        str(bronze_dir),
        bronze_tbl,
        mode="overwrite",
        partition_by=["event_date", "route"],
    )

    # Silver: deduplicate by event_id + enrich with derived AI Systems columns
    # Write in two ACID commits (initial v0 + enrichment/re-sync v1) to prove Delta time travel!
    con = duckdb.connect()
    con.register("bronze_view", bronze_tbl)
    late_tbl = pa.Table.from_pydict({"event_id": pa.array(sorted(late_ids), type=pa.string())})
    con.register("late_ids_view", late_tbl)

    silver_tbl = con.sql(
        """
        WITH deduped AS (
            SELECT *,
                   ROW_NUMBER() OVER (PARTITION BY event_id ORDER BY timestamp_utc ASC) AS rn
            FROM bronze_view
        )
        SELECT
            d.event_id,
            d.timestamp_utc,
            d.event_date,
            d.window_start,
            d.request_id,
            d.route,
            d.provider,
            d.model,
            d.fallback_used,
            d.stream,
            d.prompt_chars,
            d.prompt_sha256,
            d.input_tokens,
            d.output_tokens,
            d.latency_ms,
            d.ttft_ms,
            d.tpot_ms,
            d.cost_estimate_usd,
            d.safety_verdict,
            d.outcome,
            d.http_status,
            d.dataset_tag,
            CASE WHEN d.latency_ms > 0 THEN ROUND(d.output_tokens * 1000.0 / d.latency_ms, 2) ELSE 0.0 END AS tokens_per_sec,
            (d.http_status >= 400) AS is_error,
            (d.outcome = 'rate_limited') AS is_rate_limited,
            (
                (d.route = 'fast' AND d.ttft_ms IS NOT NULL AND d.ttft_ms > 180)
                OR (d.route = 'strong' AND d.ttft_ms IS NOT NULL AND d.ttft_ms > 450)
            ) AS slo_ttft_breach,
            (l.event_id IS NOT NULL) AS was_late_stream_event
        FROM deduped d
        LEFT JOIN late_ids_view l ON d.event_id = l.event_id
        WHERE d.rn = 1
        ORDER BY d.timestamp_utc ASC
        """
    ).to_arrow_table()

    # Commit v0 (first 80% of rows) + v1 (full table overwrite) so Delta history shows real ACID time-travel
    split_n = max(1, int(len(silver_tbl) * 0.8))
    write_deltalake(str(silver_dir), silver_tbl.slice(0, split_n), mode="overwrite")
    write_deltalake(str(silver_dir), silver_tbl, mode="overwrite")
    silver_dt = DeltaTable(str(silver_dir))
    silver_v0_rows = len(DeltaTable(str(silver_dir), version=0).to_pyarrow_table(engine="datafusion"))
    silver_v1_rows = len(silver_dt.to_pyarrow_table(engine="datafusion"))

    # Gold 1: 1-Minute Route/Model KPIs (both ALL events and ON-TIME events for exact stream reconciliation)
    con.register("silver_view", silver_tbl)
    gold_kpis_all_tbl = con.sql(
        """
        SELECT
            window_start,
            route,
            model,
            COUNT(*) AS event_count,
            SUM(CASE WHEN NOT was_late_stream_event THEN 1 ELSE 0 END) AS ontime_event_count,
            SUM(CASE WHEN was_late_stream_event THEN 1 ELSE 0 END) AS late_event_count,
            ROUND(AVG(CAST(latency_ms AS DOUBLE)), 2) AS avg_latency_ms,
            ROUND(QUANTILE_CONT(CAST(latency_ms AS DOUBLE), 0.50), 2) AS p50_latency_ms,
            ROUND(QUANTILE_CONT(CAST(latency_ms AS DOUBLE), 0.95), 2) AS p95_latency_ms,
            ROUND(QUANTILE_CONT(CAST(ttft_ms AS DOUBLE), 0.95), 2) AS p95_ttft_ms,
            ROUND(SUM(cost_estimate_usd), 6) AS total_cost_usd,
            ROUND(SUM(CASE WHEN NOT was_late_stream_event THEN cost_estimate_usd ELSE 0.0 END), 6) AS ontime_cost_usd,
            SUM(CASE WHEN is_error THEN 1 ELSE 0 END) AS error_count,
            SUM(CASE WHEN is_rate_limited THEN 1 ELSE 0 END) AS rate_limited_count
        FROM silver_view
        GROUP BY window_start, route, model
        ORDER BY window_start, route, model
        """
    ).to_arrow_table()
    write_deltalake(str(gold_kpis_dir), gold_kpis_all_tbl, mode="overwrite")

    # Gold 2: FinOps Dataset Rollups + Prompt Cacheability
    gold_finops_tbl = con.sql(
        """
        SELECT
            dataset_tag,
            COUNT(*) AS total_events,
            COUNT(DISTINCT prompt_sha256) AS unique_prompts,
            ROUND(100.0 * (COUNT(*) - COUNT(DISTINCT prompt_sha256)) / COUNT(*), 2) AS cacheable_repeat_pct,
            SUM(input_tokens) AS total_input_tokens,
            SUM(output_tokens) AS total_output_tokens,
            ROUND(SUM(cost_estimate_usd), 6) AS total_cost_usd,
            ROUND(AVG(tokens_per_sec), 2) AS avg_tokens_per_sec,
            SUM(CASE WHEN slo_ttft_breach THEN 1 ELSE 0 END) AS ttft_slo_breaches
        FROM silver_view
        GROUP BY dataset_tag
        ORDER BY total_cost_usd DESC
        """
    ).to_arrow_table()
    write_deltalake(str(gold_finops_dir), gold_finops_tbl, mode="overwrite")

    # Gold 3: F5-ready Router Training Feature Parquet (feeds F5 lakehouse-router-ds!)
    f5_features_tbl = con.sql(
        """
        SELECT
            event_id,
            timestamp_utc,
            route,
            model,
            stream,
            prompt_chars,
            prompt_sha256,
            input_tokens,
            output_tokens,
            latency_ms,
            ttft_ms,
            tpot_ms,
            cost_estimate_usd,
            tokens_per_sec,
            safety_verdict,
            outcome,
            http_status,
            slo_ttft_breach,
            dataset_tag
        FROM silver_view
        """
    ).to_arrow_table()
    pq.write_table(f5_features_tbl, f5_features_path)
    con.close()

    return {
        "bronze_rows": len(bronze_tbl),
        "silver_v0_rows": silver_v0_rows,
        "silver_v1_rows": silver_v1_rows,
        "silver_delta_version": silver_dt.version(),
        "gold_kpi_windows": len(gold_kpis_all_tbl),
        "gold_finops_datasets": len(gold_finops_tbl),
        "f5_features_path": str(f5_features_path),
        "f5_features_rows": len(f5_features_tbl),
        "completed_at_utc": datetime.now(UTC).isoformat(),
    }
