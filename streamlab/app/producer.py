from __future__ import annotations

import hashlib
import json
import random
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.schemas.gateway_event import GatewayEvent  # noqa: E402

LIVE_F1_JSONL = REPO_ROOT / "data" / "local" / "f1_azure_events_live.jsonl"


def _iso(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def build_replay_events(
    live_jsonl: Path = LIVE_F1_JSONL,
    n_synthetic: int = 500,
    n_late: int = 16,
    n_duplicates: int = 20,
    seed: int = 2026,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """
    Build a realistic stream of GatewayEvent v1 records combining:
      - Real live Azure F1 events (re-anchored onto the stream's base 6-minute window)
      - Synthetic multi-route, multi-model, streaming/non-streaming traffic
      - Out-of-order events within the 30s watermark
      - Deliberate late-arriving events (>90s behind watermark)
      - Deliberate duplicate event_ids (to prove exactly-once dedup)
    """
    rng = random.Random(seed)
    base_ts = datetime(2026, 12, 26, 12, 0, 0, tzinfo=UTC)
    events: list[dict[str, Any]] = []

    # 1. Load real live F1 Azure events (re-timed cleanly into minute 0 so they flow through windows)
    live_loaded = 0
    if live_jsonl.exists():
        for idx, line in enumerate(live_jsonl.read_text(encoding="utf-8-sig").splitlines()):
            if not line.strip():
                continue
            raw = json.loads(line)
            ev = GatewayEvent(**raw).model_dump(mode="json")
            ev["timestamp_utc"] = _iso(base_ts + timedelta(seconds=idx * 1.2))
            events.append(ev)
            live_loaded += 1

    # 2. Synthetic 6-minute stream with realistic latency, TTFT, cost, burst 429s, and prompt reuse
    models_by_route = {
        "fast": [("foundry", "gpt-4o-mini", 0.15, 0.60), ("foundry", "phi-4-mini", 0.10, 0.40)],
        "strong": [("foundry", "gpt-4o", 2.50, 10.00), ("foundry", "o3-mini", 1.10, 4.40)],
    }
    dataset_tags = ["mbpp", "gsm8k", "prod_replay", "sre_chat", "rag_eval", "smoke_test"]
    prompt_pool = [
        hashlib.sha256(f"canonical_prompt_{i}".encode()).hexdigest() for i in range(60)
    ]

    out_of_order_in_watermark = 0
    for i in range(n_synthetic):
        # Spread across 6 minutes (0..359s), monotonically progressing with small jitter
        nominal_sec = (i / max(n_synthetic - 1, 1)) * 355.0
        # Inject 24 out-of-order events safely inside the 30s watermark (-5s..-20s)
        if i >= 40 and i % 20 == 0 and out_of_order_in_watermark < 24:
            ev_sec = max(0.0, nominal_sec - rng.uniform(6.0, 20.0))
            out_of_order_in_watermark += 1
        else:
            ev_sec = nominal_sec + rng.uniform(-1.5, 1.5)
        ev_ts = base_ts + timedelta(seconds=max(0.0, ev_sec))

        route = "fast" if rng.random() < 0.68 else "strong"
        provider, model, in_rate, out_rate = rng.choice(models_by_route[route])
        stream = rng.random() < 0.55
        is_burst_min = 120.0 <= ev_sec < 180.0  # Minute 2 has a traffic/latency burst!

        if is_burst_min and rng.random() < 0.12:
            outcome = "rate_limited"
            http_status = 429
            safety_verdict = "error_bypass" if rng.random() < 0.5 else "allow"
            input_tokens = rng.randint(20, 140)
            output_tokens = 0
            latency_ms = rng.randint(8, 25)
            ttft_ms = None
            tpot_ms = None
        else:
            is_fallback = route == "strong" and rng.random() < 0.06
            outcome = "ok"
            http_status = 200
            safety_verdict = "error_bypass" if (is_burst_min and rng.random() < 0.18) else "allow"
            input_tokens = rng.randint(45, 420) if route == "fast" else rng.randint(150, 950)
            output_tokens = rng.randint(30, 260) if route == "fast" else rng.randint(120, 620)
            base_lat = rng.randint(180, 720) if route == "fast" else rng.randint(650, 2100)
            latency_ms = int(base_lat * (1.45 if is_burst_min else 1.0))
            if stream:
                base_ttft = rng.randint(60, 165) if route == "fast" else rng.randint(140, 390)
                ttft_ms = int(base_ttft * (1.45 if is_burst_min else 1.0))
                tpot_ms = round(max(1.5, (latency_ms - ttft_ms) / max(output_tokens - 1, 1)), 3)
            else:
                ttft_ms = None
                tpot_ms = None

        cost_usd = round((input_tokens * in_rate + output_tokens * out_rate) / 1_000_000.0, 6)
        # Skew prompt pool so ~30% are cacheable repeats
        p_hash = prompt_pool[rng.randint(0, 12)] if rng.random() < 0.35 else rng.choice(prompt_pool)

        ev = GatewayEvent(
            event_id=f"f4_evt_{i:04d}",
            timestamp_utc=ev_ts,
            request_id=f"req_f4_{i:04d}",
            route=route,
            provider=provider,
            model=model,
            fallback_used=(is_fallback if http_status == 200 else False),
            stream=stream,
            prompt_chars=input_tokens * 4,
            prompt_sha256=p_hash,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            ttft_ms=ttft_ms,
            tpot_ms=tpot_ms,
            cost_estimate_usd=cost_usd,
            safety_verdict=safety_verdict,
            outcome=outcome,
            http_status=http_status,
            dataset_tag=rng.choice(dataset_tags),
        ).model_dump(mode="json")
        events.append(ev)

    # 3. Append deliberate LATE-ARRIVING events (arriving at end of stream with timestamps 120–240s old!)
    for j in range(n_late):
        late_ts = base_ts + timedelta(seconds=rng.uniform(10.0, 140.0))
        ev = GatewayEvent(
            event_id=f"f4_late_{j:03d}",
            timestamp_utc=late_ts,
            request_id=f"req_late_{j:03d}",
            route="fast" if j % 2 == 0 else "strong",
            provider="foundry",
            model="gpt-4o-mini" if j % 2 == 0 else "gpt-4o",
            fallback_used=False,
            stream=True,
            prompt_chars=320,
            prompt_sha256=prompt_pool[j % len(prompt_pool)],
            input_tokens=80,
            output_tokens=60,
            latency_ms=410,
            ttft_ms=125,
            tpot_ms=4.83,
            cost_estimate_usd=0.000048 if j % 2 == 0 else 0.0008,
            safety_verdict="allow",
            outcome="ok",
            http_status=200,
            dataset_tag="late_arrival_test",
        ).model_dump(mode="json")
        events.append(ev)

    # 4. Append deliberate DUPLICATE event_ids (testing idempotent dedup in stream + Silver Delta)
    for d in range(n_duplicates):
        dup = dict(events[d + 5])
        events.append(dup)

    stats = {
        "live_f1_events": live_loaded,
        "synthetic_events": n_synthetic,
        "out_of_order_within_watermark": out_of_order_in_watermark,
        "late_events_injected": n_late,
        "duplicate_events_injected": n_duplicates,
        "total_emitted": len(events),
        "unique_event_ids": len({e["event_id"] for e in events}),
    }
    return events, stats


def publish_to_redpanda(
    events: list[dict[str, Any]],
    *,
    bootstrap_servers: str = "localhost:19092",
    topic: str = "gateway.events.v1",
) -> int:
    from kafka import KafkaProducer
    from kafka.admin import KafkaAdminClient, NewTopic
    from kafka.errors import TopicAlreadyExistsError

    admin = KafkaAdminClient(bootstrap_servers=bootstrap_servers, client_id="streamlab-admin")
    try:
        for tname in (topic, "gateway.kpis.1m", "gateway.events.late"):
            try:
                admin.create_topics([NewTopic(name=tname, num_partitions=3, replication_factor=1)])
            except TopicAlreadyExistsError:
                pass
    finally:
        admin.close()

    producer = KafkaProducer(
        bootstrap_servers=bootstrap_servers,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        acks="all",
    )
    sent = 0
    try:
        for ev in events:
            producer.send(topic, key=ev["route"], value=ev)
            sent += 1
        producer.flush()
    finally:
        producer.close()
    return sent
