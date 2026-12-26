# F4: `streamlab` — Local Streaming & Delta Lakehouse Primitives (`D:\`, \$0)

Replays real **F1 `GatewayEvent` v1** telemetry (`40` live Azure F1 events + `500` multi-window burst/out-of-order events + `16` late-arriving events + `20` duplicate `event_id`s = `576` raw records) through a live **Redpanda (Kafka API)** broker, proves **per-partition event-time watermarks**, **1-minute tumbling / 5-minute sliding windows**, **late-data side outputs**, and **atomic crash-recovery checkpoints**, builds a **Bronze / Silver / Gold Delta Lake** medallion pipeline on `D:\`, and reconciles streaming vs. batch outputs to **0 drift**.

## Verified Live Run Summary ([pipeline_report.md](docs/pipeline_report.md))

| Primitive / Metric | Verified Result |
|---|---|
| **Live Redpanda Broker (`localhost:19092`, 3 partitions)** | Produced `576` -> Consumed `576` events (`4.47 s`), published `26` KPIs (`gateway.kpis.1m`) + `16` late (`gateway.events.late`) |
| **Per-Partition 30s Watermark & Out-of-Order Handling** | Captured all `23` out-of-order within-watermark events; isolated **exact `16/16`** late-arriving events into side output |
| **Mid-Stream Crash Recovery & Exactly-Once Dedup** | Restored from atomic `stream_state.json` + replayed 10 overlapping events -> caught **all `30/30`** duplicates (`0` double-counting) |
| **1m Tumbling & 5m Sliding Windows** | `26` 1-minute KPI windows emitted + `6` 5-minute sliding-window TTFT SLO breach alerts detected |
| **Delta Lake Medallion (`D:\streamlab\data\lakehouse\`)** | Bronze `576` partitioned rows -> Silver ACID time-travel (`v0=444` -> `v3=556` unique) -> Gold `26` windows + `556` F5 ML feature rows |
| **Stream-vs-Batch Reconciliation** | **`540 == 540` events (`0` drift)** and **`\$0.511522 == \$0.511522` (`\$0.000000` drift)** |

## Real-World Distributed Systems Insight Captured
Initial single-consumer reads across 3 route-keyed partitions exposed **cross-partition watermark skew** (reading partition 0 ahead to minute 5 caused a naive global watermark to drop 131 valid events from partition 1!). Switching to **per-partition (`route`) watermarks** (matching Apache Flink's Kafka `WatermarkGenerator` semantics) restored exact `16/16` late-event isolation and `540/540` on-time accuracy.

## System Architecture & Streaming Data-Flow Diagrams

Generated programmatically via [scripts/generate_diagrams.py](scripts/generate_diagrams.py) (300-DPI PNG + SVG + Interactive HTML):

- **Style 2 — Cloud Icon Clusters:** [PNG](docs/diagrams/f4_cloud_icon_clusters.png) · [SVG](docs/diagrams/f4_cloud_icon_clusters.svg) · [Interactive HTML](docs/diagrams/f4_cloud_icon_clusters.html)
- **Style 3 — ByteByteGo Illustrated Flow:** [PNG](docs/diagrams/f4_bytebytego_flow.png) · [SVG](docs/diagrams/f4_bytebytego_flow.svg) · [Interactive HTML](docs/diagrams/f4_bytebytego_flow.html)
- **Style 6 — Streaming & Lakehouse Data-Flow Pipeline:** [PNG](docs/diagrams/f4_streaming_pipeline.png) · [SVG](docs/diagrams/f4_streaming_pipeline.svg)

![F4 Cloud Icon Clusters](docs/diagrams/f4_cloud_icon_clusters.png)

![F4 ByteByteGo Illustrated Flow](docs/diagrams/f4_bytebytego_flow.png)

![F4 Streaming Data-Flow Pipeline](docs/diagrams/f4_streaming_pipeline.png)

## Quickstart (Split Profiles for 16 GB RAM & `D:\` Hygiene)

```powershell
cd d:\azure-project-suite\streamlab
uv sync
uv run ruff check .
uv run pytest -v

# Run live Redpanda + Stateful Streaming + Delta Lake E2E (auto-teardown after):
docker compose --profile broker up -d --wait
uv run python scripts/run_streamlab_e2e.py --broker redpanda
docker compose --profile broker down
```
