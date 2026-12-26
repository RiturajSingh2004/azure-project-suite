# Project F4 (`streamlab`) — Streaming & Delta Lakehouse Verification Report

**Broker Mode:** `redpanda` (`localhost:19092`) · **Total End-to-End Runtime:** `4981.5 ms` · **Storage Root:** `D:\azure-project-suite\streamlab\data\`

## 1. Ingestion, Watermark, Checkpoint Recovery & Exactly-Once Metrics

| Metric | Verified Value |
|---|---:|
| Real Live F1 Azure Events Replayed | `40` |
| Synthetic Multi-Window Events | `500` (incl. `23` out-of-order inside 30s watermark) |
| Total Raw Records Emitted | `576` (`556` unique `event_id`s) |
| Mid-Stream Crash-Recovery Replay Overlap | `10` re-delivered events after restore from checkpoint `#1` (`286` seen) |
| Exactly-Once Deduplicated Events | `30` (20 injected + 10 crash-replay overlap = 30 caught, 0 double-counted) |
| On-Time Events Aggregated into 1m Tumbling Windows | `540` across `26` windows |
| Late-Arriving Events Routed to `gateway.events.late` | `16` |
| 5-Minute Sliding Window SLO Breach Alerts Triggered | `6` |
| Redpanda Produce + Consume Roundtrip | `4474.0 ms` |
| Stateful Stream Processing + Checkpoint | `41.9 ms` |
| Bronze -> Silver -> Gold Delta Lake Pipeline | `256.4 ms` |

## 2. Delta Lake Medallion & ACID Time-Travel Verification

| Layer | Delta Table / Artifact | Verified State |
|---|---|---|
| **Bronze** | `data/lakehouse/bronze/gateway_events` | `576` raw validated rows partitioned by `(event_date, route)` |
| **Silver** | `data/lakehouse/silver/gateway_events_clean` | Delta ACID time-travel verified: `v0=444` rows -> `v3=556` deduplicated rows |
| **Gold (KPIs)** | `data/lakehouse/gold/route_minute_kpis` | `26` route/model 1-minute KPI windows |
| **Gold (F5 Spine)** | `data/lakehouse/gold/router_training_features.parquet` | `556` ML-ready routing feature rows for **F5 (`lakehouse-router-ds`)** |

## 3. Stream-vs-Batch Reconciliation Proof

| Check | Stream (1m Windows) | Batch Gold Delta (`ontime`) | Late Side-Output | Drift | Status |
|---|---:|---:|---:|---:|---|
| **Event Count** | `540` | `540` | `16` (Batch total `556`) | `0` | **EXACT MATCH** |
| **Total Cost (USD)** | `$0.511522` | `$0.511522` | `$0.006784` | `$0.00000000` | **EXACT MATCH** |

## 4. Gold FinOps Dataset Rollups & Prompt Cacheability

| dataset_tag | total_events | unique_prompts | cacheable_repeat_pct | total_input_tokens | total_output_tokens | total_cost_usd | avg_tokens_per_sec | ttft_slo_breaches |
|---|---|---|---|---|---|---|---|---|
| sre_chat | 99 | 42 | 57.58 | 32104 | 19945 | 0.10837 | 304.93 | 5 |
| rag_eval | 71 | 38 | 46.48 | 20493 | 15955 | 0.089817 | 356.66 | 2 |
| gsm8k | 86 | 40 | 53.49 | 25578 | 17824 | 0.089704 | 339.03 | 2 |
| smoke_test | 94 | 45 | 52.13 | 27086 | 18835 | 0.085465 | 329.14 | 2 |
| prod_replay | 82 | 42 | 48.78 | 25647 | 16781 | 0.084448 | 325.71 | 4 |
| mbpp | 69 | 38 | 44.93 | 18876 | 13210 | 0.053308 | 314.47 | 1 |
| late_arrival_test | 16 | 16 | 0.0 | 1280 | 960 | 0.006784 | 146.34 | 0 |
| capability_stream | 1 | 1 | 0.0 | 11 | 16 | 0.000188 | 192.77 | 0 |
| capability_test | 2 | 2 | 0.0 | 20 | 26 | 0.00016 | 1300.0 | 0 |
| ratelimit_test | 16 | 1 | 93.75 | 32 | 80 | 2.7e-05 | 418.49 | 0 |
| ratelimit_async | 18 | 1 | 94.44 | 26 | 65 | 2.2e-05 | 293.63 | 0 |
| safety_block_test | 1 | 1 | 0.0 | 12 | 15 | 6e-06 | 1500.0 | 0 |
| live_stream_test | 1 | 1 | 0.0 | 12 | 17 | 6e-06 | 191.01 | 0 |
