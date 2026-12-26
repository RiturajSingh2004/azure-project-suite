# F3: `az-rag-agent` — \$0 2-Way Vector Retrieval Benchmark + Multi-Tool Agent over F2 SQL MCP

Grounded RAG & multi-tool agent service comparing **Azure AI Search Free** (`F0`, 50 MB cap, HNSW + BM25 + RRF) against **Azure Cosmos DB for NoSQL Free** (`1,000 RU/s`, `25 GB`, DiskANN + `FullTextScore` BM25 + `ORDER BY RANK RRF`) on identical 384-dim neural embeddings (`BAAI/bge-small-en-v1.5`, ONNX cached on `D:\`), ingesting source runbooks from **Azure Blob Storage**, and orchestrating live **F2 (`az-sql-analyst`)** queries against **Always-Free Azure SQL**.

## Live 36-Query 2-Way Azure Benchmark ([benchmark_report.md](evals/benchmark_report.md))

Evaluated live against `srch-azsuite-rs04` (`centralus`, `SKU=free`) and `cosmos-azsuite-rs04` (`eastus2`, `enableFreeTier=true`, `400 RU/s`) across 36 queries (`12 exact_code`, `12 semantic_paraphrase`, `12 hybrid_sre`) with 10,000-resample bootstrap 95% CIs and paired permutation tests:

| Backend | Mode | Recall@3 | Recall@5 | MRR@5 | nDCG@5 | p50 / p95 Latency | Mean RU | Groundedness |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`azure_search`** (`F0`) | `bm25` | 71.3% | 79.2% | 98.6% | 90.4% | 250.3 / 290.9 ms | N/A | 100.0% |
| **`azure_search`** (`F0`) | `vector` (HNSW) | 68.1% | 79.2% | 95.8% | 88.5% | 262.9 / 279.2 ms | N/A | 100.0% |
| **`azure_search`** (`F0`) | **`hybrid_rrf`** | **73.6%** | **83.3%** | **98.1%** | **91.3%** | **268.1 / 281.1 ms** | N/A | **100.0%** |
| **`cosmos_diskann`** (Free) | `bm25` | 69.4% | 78.7% | 94.0% | 85.3% | 1940.8 / 2078.4 ms | 19.89 RU | 100.0% |
| **`cosmos_diskann`** (Free) | `vector` (DiskANN) | 68.1% | 79.2% | 95.8% | 88.5% | 979.4 / 985.5 ms | **4.59 RU** | 100.0% |
| **`cosmos_diskann`** (Free) | **`hybrid_rrf`** | **71.3%** | **79.2%** | **98.1%** | **89.8%** | **2438.4 / 2674.2 ms** | **20.86 RU** | **100.0%** |

### Key Systems & Data Science Takeaways
1. **Exact ANN Vector Convergence:** HNSW (`azure_search`) and DiskANN (`cosmos_diskann`) achieved identical vector-only accuracy (`88.5%` nDCG@5, `95.8%` MRR@5, `79.2%` R@5).
2. **Hybrid RRF Wins on Both Engines:** Fusing BM25 + dense vectors lifted nDCG@5 over single-modality search on both Azure AI Search (`91.3%`, `+2.78 pp` vs vector) and Cosmos DB (`89.8%`, `+4.51 pp` vs BM25).
3. **Latency vs. Storage/Co-Location Trade-Off:** Azure AI Search Free was **~9x faster** on cross-partition hybrid RRF (`281 ms` vs `2,674 ms` p95, paired permutation **$p < 0.0001$**), while Cosmos DB Free delivers **500x more free storage** (`25 GB` vs `50 MB`), zero indexer lag, co-located operational JSON + embeddings, and ultra-cheap pure DiskANN vector queries (**`4.59 RU`** ≈ 217 QPS headroom on the 1,000 RU/s lifetime free tier).

## System Architecture & Multi-Tool Sequence Diagrams

Generated programmatically via [scripts/generate_diagrams.py](scripts/generate_diagrams.py) (300-DPI PNG + SVG + Interactive HTML):

- **Style 2 — Cloud Icon Clusters:** [PNG](docs/diagrams/f3_cloud_icon_clusters.png) · [SVG](docs/diagrams/f3_cloud_icon_clusters.svg) · [Interactive HTML](docs/diagrams/f3_cloud_icon_clusters.html)
- **Style 3 — ByteByteGo Illustrated Flow:** [PNG](docs/diagrams/f3_bytebytego_flow.png) · [SVG](docs/diagrams/f3_bytebytego_flow.svg) · [Interactive HTML](docs/diagrams/f3_bytebytego_flow.html)
- **Style 5 — Multi-Tool Sequence Trace:** [PNG](docs/diagrams/f3_multitool_sequence.png) · [SVG](docs/diagrams/f3_multitool_sequence.svg)

![F3 Cloud Icon Clusters](docs/diagrams/f3_cloud_icon_clusters.png)

![F3 ByteByteGo Illustrated Flow](docs/diagrams/f3_bytebytego_flow.png)

![F3 Multi-Tool Sequence Trace](docs/diagrams/f3_multitool_sequence.png)

## Quickstart

```powershell
cd d:\azure-project-suite\az-rag-agent
uv sync
uv run ruff check .
uv run pytest -v
uv run python -m evals.run_benchmark --backends local --embedder bge_small
```
