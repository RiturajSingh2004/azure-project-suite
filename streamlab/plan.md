# Project F4: `streamlab` — Local Streaming & Batch Lakehouse Primitives (Redpanda + Flink Semantics + Delta/PySpark on `D:\`)

**Track:** Free (Local, **\$0** cloud cost)  
**Roles targeted:** AI Systems Engineer · Data Scientist · Data/Platform Engineer  
**Primary objective:** Replay real F1 `GatewayEvent` v1 telemetry (`data/local/f1_azure_events_live.jsonl` + deterministic burst, duplicate, and late-arriving event scenarios) through a real **Redpanda (Kafka API)** broker, prove **event-time watermarks, tumbling/sliding window aggregations, late-data side outputs, and checkpoint crash-recovery**, build a **Bronze / Silver / Gold Delta Lake** medallion pipeline with **stream-vs-batch reconciliation**, and output a Gold feature table (`router_training_features.parquet`) ready for **F5 (`lakehouse-router-ds`)**.

---

## 1. Hardware & Disk Hygiene Guardrails (16 GB RAM, `C:` at 98%, `D:` at 160 GB free)

- **All persistent data, checkpoints, Redpanda WAL, and Bronze/Silver/Gold Delta tables live strictly on `D:\azure-project-suite\streamlab\data\`** (gitignored).
- **Split Docker Compose profiles (`docker-compose.yml`):**
  - `broker`: lightweight single-node **Redpanda** (`localhost:19092`, `--memory 512M`, `--smp 1`, data bind-mounted on `D:\`).
  - `stream`: Redpanda + Apache Flink JobManager/TaskManager (never combined with `batch`).
  - `batch`: Spark local container (optional; native Python/Delta/DuckDB/PySpark runs directly on `D:\` to avoid adding 2+ GB of Docker layers to `C:\Users\...\docker_data.vhdx` while `C:` has < 4 GB free).
- **Shared Contract:** Strictly validates every produced and consumed record against `shared/schemas/gateway_event.py` (`GatewayEvent` v1).

---

## 2. Streaming & Lakehouse Primitives Proved

1. **Kafka / Redpanda Producer (`app/producer.py`):**
   - Replays the **40 real live Azure F1 events** + **500 synthetic multi-window events** across `fast` and `strong` routes, injecting:
     - **24 out-of-order within-watermark events** (event time 5–20s behind current max — handled cleanly inside the 30s watermark!)
     - **16 late-arriving events** (event time 60–180s behind watermark — routed to `gateway.events.late` side-output topic & DLQ!)
     - **20 intentional duplicate `event_id` records** (proving idempotent deduplication in both stream state and Silver Delta merge!)
   - Partition-keyed by `route` on topic `gateway.events.v1` (3 partitions).
2. **Stateful Event-Time Stream Processor (`app/stream_processor.py`) + Apache Flink SQL (`flink/gateway_windows.sql`):**
   - Tracks per-partition event-time watermark `W = max_event_ts - 30s`.
   - Computes **1-minute Tumbling Windows** (`route`, `model`: count, p50/p95 `latency_ms`, p95 `ttft_ms`, `sum(cost_estimate_usd)`, error/429 rate) and **5-minute Sliding Windows** (1-min hop) for SLO breach detection (`p95_ttft_ms > 180` on `fast`).
   - Emits closed windows to `gateway.kpis.1m` + Parquet sink, routes late events (`event_ts < W`) to `gateway.events.late` side output, and writes **atomic JSON state checkpoints** (`data/checkpoints/stream_state.json`) proving crash-recovery with zero double-counting!
   - Pairs with production **Apache Flink SQL DDL** (`flink/gateway_windows.sql`) ready for Flink 1.20+ clusters and **P1 Event Hubs Kafka**.
3. **Medallion Delta Lake Batch Pipeline (`app/lakehouse_batch.py`):**
   - **Bronze (`data/lakehouse/bronze/gateway_events`):** Raw validated `GatewayEvent` v1 Delta table partitioned by `event_date` and `route`.
   - **Silver (`data/lakehouse/silver/gateway_events_clean`):** Deduplicated by `event_id` (proving Delta Lake ACID versioning v0 -> v1), enriched with `tokens_per_sec`, `is_error`, `is_rate_limited`, `slo_ttft_breach`.
   - **Gold (`data/lakehouse/gold/route_minute_kpis` & `gold/router_training_features.parquet`):** Aggregated 1-minute KPIs + prompt-level routing feature matrix (`prompt_chars`, `input_tokens`, `route`, `latency_ms`, `cost_estimate_usd`, `outcome`, `dataset_tag`) ready for **F5 (`lakehouse-router-ds`)**.
   - **Stream-vs-Batch Reconciliation (`app/reconcile.py`):** Verifies that live streaming 1-minute window totals (on-time events) reconcile against Gold Delta batch aggregates with **0 row mismatch** and **< \$1e-6** cost delta!

---

## 3. Diagrams (Mandatory per `GEMINI.md`)
- Style 2 — Cloud Icon Clusters (`f4_cloud_icon_clusters.{png,svg,html}`)
- Style 3 — ByteByteGo Illustrated Flow (`f4_bytebytego_flow.{png,svg,html}`)
- Style 6 — Data-Flow / Streaming Pipeline (`f4_streaming_pipeline.{png,svg}`) with inline throughput, watermark, checkpoint, and reconciliation telemetry pills.
