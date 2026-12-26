from __future__ import annotations

from pathlib import Path
from typing import Any

import duckdb
from deltalake import DeltaTable


def reconcile_stream_vs_batch(
    stream_kpis_parquet: Path,
    gold_kpis_delta_dir: Path,
) -> dict[str, Any]:
    """
    Reconciles live streaming 1-minute tumbling KPIs against Gold Delta batch aggregates.
    Because batch Silver includes late-arriving events (tagged with was_late_stream_event=True),
    comparing stream totals against Gold's `ontime_event_count` & `ontime_cost_usd` must yield
    ZERO drift (0 row diff, < $1e-6 cost diff), while exposing the exact late-data delta!
    """
    con = duckdb.connect()
    gold_tbl = DeltaTable(str(gold_kpis_delta_dir)).to_pyarrow_table(engine="datafusion")
    con.register("gold_kpis", gold_tbl)

    row = con.execute(
        f"""
        WITH s AS (
            SELECT
                SUM(event_count) AS stream_events,
                ROUND(SUM(total_cost_usd), 6) AS stream_cost_usd,
                COUNT(*) AS stream_windows
            FROM read_parquet('{stream_kpis_parquet.as_posix()}')
        ),
        g AS (
            SELECT
                SUM(event_count) AS batch_total_events,
                SUM(ontime_event_count) AS batch_ontime_events,
                SUM(late_event_count) AS batch_late_events,
                ROUND(SUM(total_cost_usd), 6) AS batch_total_cost_usd,
                ROUND(SUM(ontime_cost_usd), 6) AS batch_ontime_cost_usd,
                COUNT(*) AS batch_windows
            FROM gold_kpis
        )
        SELECT * FROM s CROSS JOIN g
        """
    ).fetchone()
    con.close()

    (
        stream_events,
        stream_cost_usd,
        stream_windows,
        batch_total_events,
        batch_ontime_events,
        batch_late_events,
        batch_total_cost_usd,
        batch_ontime_cost_usd,
        batch_windows,
    ) = row

    ontime_event_diff = int(stream_events) - int(batch_ontime_events)
    ontime_cost_diff = round(abs(float(stream_cost_usd) - float(batch_ontime_cost_usd)), 8)

    return {
        "stream_events": int(stream_events),
        "batch_ontime_events": int(batch_ontime_events),
        "batch_late_events": int(batch_late_events),
        "batch_total_events": int(batch_total_events),
        "ontime_event_diff": ontime_event_diff,
        "stream_cost_usd": float(stream_cost_usd),
        "batch_ontime_cost_usd": float(batch_ontime_cost_usd),
        "batch_total_cost_usd": float(batch_total_cost_usd),
        "ontime_cost_diff_usd": ontime_cost_diff,
        "stream_windows": int(stream_windows),
        "batch_windows": int(batch_windows),
        "reconciled_exact": (ontime_event_diff == 0 and ontime_cost_diff < 1e-5),
    }
