from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.schemas.gateway_event import GatewayEvent  # noqa: E402


def _parse_ts(ts_str: str) -> datetime:
    dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _floor_minute(dt: datetime) -> datetime:
    return dt.replace(second=0, microsecond=0)


class StatefulEventTimeProcessor:
    """
    Flink-semantics event-time stream processor:
      - Validates records against canonical GatewayEvent v1
      - Tracks monotonic event-time watermark W = max_event_ts - watermark_delay_s
      - Deduplicates by event_id (exactly-once state)
      - Routes events arriving past closed window watermark to late-data side output
      - Emits 1-minute tumbling KPI windows & 5-minute sliding (1-min hop) SLO alerts
      - Supports atomic JSON checkpoint save/restore for crash-recovery verification
    """

    def __init__(self, watermark_delay_s: int = 30, checkpoint_path: Path | None = None) -> None:
        self.watermark_delay_s = watermark_delay_s
        self.checkpoint_path = checkpoint_path
        # Per-partition (keyed by route) event-time watermarks — exact Flink Kafka source semantics!
        self.partition_max_ts: dict[str, datetime] = {}
        self.partition_watermarks: dict[str, datetime] = {}
        self.seen_event_ids: set[str] = set()
        self.duplicate_count: int = 0
        self.processed_ontime_count: int = 0
        self.late_events: list[dict[str, Any]] = []
        # Key: (window_start_iso, route, model) -> list of raw numeric dicts
        self.open_windows: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.closed_window_keys: set[str] = set()
        self.emitted_kpis_1m: list[dict[str, Any]] = []
        self.slo_alerts_5m: list[dict[str, Any]] = []
        self.checkpoint_count: int = 0

    def save_checkpoint(self) -> Path | None:
        if self.checkpoint_path is None:
            return None
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "watermark_delay_s": self.watermark_delay_s,
            "partition_max_ts": {k: v.isoformat() for k, v in self.partition_max_ts.items()},
            "partition_watermarks": {k: v.isoformat() for k, v in self.partition_watermarks.items()},
            "seen_event_ids": sorted(self.seen_event_ids),
            "duplicate_count": self.duplicate_count,
            "processed_ontime_count": self.processed_ontime_count,
            "late_events": self.late_events,
            "open_windows": dict(self.open_windows),
            "closed_window_keys": sorted(self.closed_window_keys),
            "emitted_kpis_1m": self.emitted_kpis_1m,
            "slo_alerts_5m": self.slo_alerts_5m,
            "checkpoint_count": self.checkpoint_count + 1,
        }
        tmp = self.checkpoint_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload), encoding="utf-8")
        os.replace(tmp, self.checkpoint_path)
        self.checkpoint_count += 1
        return self.checkpoint_path

    @classmethod
    def restore_checkpoint(cls, checkpoint_path: Path) -> StatefulEventTimeProcessor:
        data = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        proc = cls(watermark_delay_s=data["watermark_delay_s"], checkpoint_path=checkpoint_path)
        proc.partition_max_ts = {k: _parse_ts(v) for k, v in data["partition_max_ts"].items()}
        proc.partition_watermarks = {k: _parse_ts(v) for k, v in data["partition_watermarks"].items()}
        proc.seen_event_ids = set(data["seen_event_ids"])
        proc.duplicate_count = int(data["duplicate_count"])
        proc.processed_ontime_count = int(data["processed_ontime_count"])
        proc.late_events = list(data["late_events"])
        proc.open_windows = defaultdict(list, data["open_windows"])
        proc.closed_window_keys = set(data["closed_window_keys"])
        proc.emitted_kpis_1m = list(data["emitted_kpis_1m"])
        proc.slo_alerts_5m = list(data["slo_alerts_5m"])
        proc.checkpoint_count = int(data["checkpoint_count"])
        return proc

    def _aggregate_window(self, key: str, items: list[dict[str, Any]]) -> dict[str, Any]:
        win_iso, route, model = key.split("|", 2)
        win_start = _parse_ts(win_iso)
        win_end = win_start + timedelta(minutes=1)
        lats = np.asarray([x["latency_ms"] for x in items], dtype=np.float64)
        ttfts = [x["ttft_ms"] for x in items if x["ttft_ms"] is not None]
        costs = [x["cost_estimate_usd"] for x in items]
        errors = sum(1 for x in items if x["http_status"] >= 400)
        rate_limited = sum(1 for x in items if x["outcome"] == "rate_limited")
        return {
            "window_start": win_start.isoformat(),
            "window_end": win_end.isoformat(),
            "route": route,
            "model": model,
            "event_count": len(items),
            "avg_latency_ms": round(float(lats.mean()), 2),
            "p50_latency_ms": round(float(np.percentile(lats, 50)), 2),
            "p95_latency_ms": round(float(np.percentile(lats, 95)), 2),
            "p95_ttft_ms": round(float(np.percentile(ttfts, 95)), 2) if ttfts else None,
            "total_cost_usd": round(float(sum(costs)), 6),
            "error_count": errors,
            "rate_limited_count": rate_limited,
        }

    def _close_expired_windows(self, route_filter: str | None = None, force_all: bool = False) -> None:
        to_close: list[str] = []
        for key in list(self.open_windows.keys()):
            win_iso, route, _ = key.split("|", 2)
            if route_filter is not None and route != route_filter:
                continue
            win_end = _parse_ts(win_iso) + timedelta(minutes=1)
            wm = self.partition_watermarks.get(route)
            if force_all or (wm is not None and wm >= win_end):
                to_close.append(key)
        for key in sorted(to_close):
            items = self.open_windows.pop(key)
            self.closed_window_keys.add(key)
            self.emitted_kpis_1m.append(self._aggregate_window(key, items))

    def process_event(self, raw: dict[str, Any]) -> str:
        ev = GatewayEvent(**raw)
        if ev.event_id in self.seen_event_ids:
            self.duplicate_count += 1
            return "duplicate"
        self.seen_event_ids.add(ev.event_id)

        ev_ts = ev.timestamp_utc.astimezone(UTC)
        prev_max = self.partition_max_ts.get(ev.route)
        if prev_max is None or ev_ts > prev_max:
            self.partition_max_ts[ev.route] = ev_ts
            self.partition_watermarks[ev.route] = ev_ts - timedelta(seconds=self.watermark_delay_s)
            self._close_expired_windows(route_filter=ev.route, force_all=False)

        win_start = _floor_minute(ev_ts)
        win_end = win_start + timedelta(minutes=1)
        win_key = f"{win_start.isoformat()}|{ev.route}|{ev.model}"
        wm = self.partition_watermarks.get(ev.route)

        # Late-event detection: window has already closed past this partition's watermark
        if (wm is not None and win_end <= wm) or win_key in self.closed_window_keys:
            self.late_events.append(ev.model_dump(mode="json"))
            return "late"

        self.open_windows[win_key].append(
            {
                "event_id": ev.event_id,
                "latency_ms": ev.latency_ms,
                "ttft_ms": ev.ttft_ms,
                "cost_estimate_usd": ev.cost_estimate_usd,
                "http_status": ev.http_status,
                "outcome": ev.outcome,
            }
        )
        self.processed_ontime_count += 1
        return "ontime"

    def flush(self) -> None:
        self._close_expired_windows(force_all=True)
        self._compute_sliding_5m_slo_alerts()
        self.save_checkpoint()

    def _compute_sliding_5m_slo_alerts(self) -> None:
        """Compute 5-minute sliding windows (1-min hop) over closed 1m KPIs to flag SLO breaches."""
        if not self.emitted_kpis_1m:
            return
        by_route: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in self.emitted_kpis_1m:
            by_route[row["route"]].append(row)

        alerts: list[dict[str, Any]] = []
        slo_ttft = {"fast": 180.0, "strong": 450.0}
        for route, rows in by_route.items():
            starts = sorted({_parse_ts(r["window_start"]) for r in rows})
            for s in starts:
                slide_end = s + timedelta(minutes=5)
                window_rows = [
                    r for r in rows
                    if s <= _parse_ts(r["window_start"]) < slide_end
                ]
                total_ev = sum(r["event_count"] for r in window_rows)
                total_err = sum(r["error_count"] for r in window_rows)
                ttft_vals = [r["p95_ttft_ms"] for r in window_rows if r["p95_ttft_ms"] is not None]
                max_p95_ttft = max(ttft_vals) if ttft_vals else 0.0
                err_pct = round((total_err / max(total_ev, 1)) * 100.0, 2)
                if max_p95_ttft > slo_ttft.get(route, 450.0) or err_pct > 5.0:
                    alerts.append(
                        {
                            "sliding_start": s.isoformat(),
                            "sliding_end": slide_end.isoformat(),
                            "route": route,
                            "window_events": total_ev,
                            "max_p95_ttft_ms": max_p95_ttft,
                            "ttft_slo_target_ms": slo_ttft.get(route, 450.0),
                            "error_rate_pct": err_pct,
                            "alert_reason": (
                                "ttft_slo_breach"
                                if max_p95_ttft > slo_ttft.get(route, 450.0)
                                else "error_rate_breach"
                            ),
                        }
                    )
        self.slo_alerts_5m = alerts

    def process_batch(
        self,
        events: Iterable[dict[str, Any]],
        checkpoint_every: int = 150,
    ) -> dict[str, int]:
        counts = {"ontime": 0, "late": 0, "duplicate": 0}
        for idx, raw in enumerate(events, start=1):
            status = self.process_event(raw)
            counts[status] += 1
            if checkpoint_every > 0 and idx % checkpoint_every == 0:
                self.save_checkpoint()
        self.flush()
        return counts

    def write_outputs(self, output_dir: Path) -> dict[str, Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        kpi_path = output_dir / "stream_kpis_1m.parquet"
        late_path = output_dir / "late_events.jsonl"
        alert_path = output_dir / "slo_alerts_5m.jsonl"

        table = pa.Table.from_pylist(self.emitted_kpis_1m)
        pq.write_table(table, kpi_path)
        late_path.write_text(
            "\n".join(json.dumps(x) for x in self.late_events) + ("\n" if self.late_events else ""),
            encoding="utf-8",
        )
        alert_path.write_text(
            "\n".join(json.dumps(x) for x in self.slo_alerts_5m) + ("\n" if self.slo_alerts_5m else ""),
            encoding="utf-8",
        )
        return {"kpis_parquet": kpi_path, "late_jsonl": late_path, "alerts_jsonl": alert_path}


def consume_from_redpanda(
    *,
    bootstrap_servers: str = "localhost:19092",
    topic: str = "gateway.events.v1",
    group_id: str = "streamlab-flink-sim-v1",
    timeout_ms: int = 3000,
) -> list[dict[str, Any]]:
    from kafka import KafkaConsumer

    consumer = KafkaConsumer(
        topic,
        bootstrap_servers=bootstrap_servers,
        group_id=group_id,
        auto_offset_reset="earliest",
        enable_auto_commit=True,
        consumer_timeout_ms=timeout_ms,
        value_deserializer=lambda b: json.loads(b.decode("utf-8")),
    )
    records: list[dict[str, Any]] = []
    try:
        for msg in consumer:
            records.append(msg.value)
    finally:
        consumer.close()
    return records


def publish_stream_outputs_to_redpanda(
    kpis: list[dict[str, Any]],
    late_events: list[dict[str, Any]],
    *,
    bootstrap_servers: str = "localhost:19092",
) -> tuple[int, int]:
    from kafka import KafkaProducer

    producer = KafkaProducer(
        bootstrap_servers=bootstrap_servers,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )
    try:
        for row in kpis:
            producer.send("gateway.kpis.1m", key=row["route"], value=row)
        for ev in late_events:
            producer.send("gateway.events.late", key=ev["route"], value=ev)
        producer.flush()
    finally:
        producer.close()
    return len(kpis), len(late_events)
