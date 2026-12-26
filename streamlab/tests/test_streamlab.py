from __future__ import annotations

from pathlib import Path

from app.lakehouse_batch import run_medallion_pipeline
from app.producer import build_replay_events
from app.reconcile import reconcile_stream_vs_batch
from app.stream_processor import StatefulEventTimeProcessor


def test_producer_validates_gateway_event_v1_and_injects_anomalies() -> None:
    events, stats = build_replay_events(n_synthetic=120, n_late=8, n_duplicates=10, seed=7)
    assert stats["late_events_injected"] == 8
    assert stats["duplicate_events_injected"] == 10
    assert stats["out_of_order_within_watermark"] > 0
    assert stats["total_emitted"] == len(events)
    assert stats["unique_event_ids"] == len(events) - 10


def test_watermark_late_routing_dedup_and_checkpoint_crash_recovery(tmp_path: Path) -> None:
    events, stats = build_replay_events(n_synthetic=160, n_late=10, n_duplicates=12, seed=11)
    ckpt = tmp_path / "checkpoints" / "state.json"

    # Run first half -> checkpoint -> simulate crash -> restore -> replay overlapping 8 events + rest
    split = len(events) // 2
    p1 = StatefulEventTimeProcessor(watermark_delay_s=30, checkpoint_path=ckpt)
    for ev in events[:split]:
        p1.process_event(ev)
    p1.save_checkpoint()
    assert ckpt.exists()

    p2 = StatefulEventTimeProcessor.restore_checkpoint(ckpt)
    for ev in events[split - 8 :]:
        p2.process_event(ev)
    p2.flush()

    # Every unique event_id must be accounted for exactly once (either ontime or late)
    assert p2.processed_ontime_count + len(p2.late_events) == stats["unique_event_ids"]
    # 12 injected duplicates + 8 crash-replay overlaps = 20 deduplicated
    assert p2.duplicate_count == 12 + 8
    # Late events (>90s behind watermark) must be captured in late side output
    assert len(p2.late_events) >= 8
    assert len(p2.emitted_kpis_1m) > 0


def test_medallion_delta_time_travel_and_exact_stream_batch_reconciliation(tmp_path: Path) -> None:
    events, stats = build_replay_events(n_synthetic=160, n_late=10, n_duplicates=12, seed=19)
    ckpt = tmp_path / "checkpoints" / "state.json"
    out_dir = tmp_path / "outputs"
    lakehouse_dir = tmp_path / "lakehouse"

    proc = StatefulEventTimeProcessor(watermark_delay_s=30, checkpoint_path=ckpt)
    proc.process_batch(events, checkpoint_every=80)
    out_paths = proc.write_outputs(out_dir)

    late_ids = {e["event_id"] for e in proc.late_events}
    batch_stats = run_medallion_pipeline(events, lakehouse_dir, late_event_ids=late_ids)
    assert batch_stats["bronze_rows"] == len(events)
    assert batch_stats["silver_v1_rows"] == stats["unique_event_ids"]
    assert batch_stats["silver_delta_version"] == 1
    assert batch_stats["silver_v0_rows"] < batch_stats["silver_v1_rows"]
    assert Path(batch_stats["f5_features_path"]).exists()

    recon = reconcile_stream_vs_batch(out_paths["kpis_parquet"], lakehouse_dir / "gold" / "route_minute_kpis")
    assert recon["reconciled_exact"] is True
    assert recon["ontime_event_diff"] == 0
    assert recon["ontime_cost_diff_usd"] < 1e-5
    assert recon["batch_ontime_events"] + recon["batch_late_events"] == stats["unique_event_ids"]
