# Project F3: `az-rag-agent` — \$0 2-Way Vector Benchmark (Azure AI Search Free vs. Cosmos DB Free DiskANN) + Multi-Tool Agent over F2 MCP

**Track:** Free (`rg-azsuite-free`, `eastus2`)  
**Roles targeted:** AI Engineer · AI Systems Engineer · Data Scientist  
**Primary objective:** Build an end-to-end grounded RAG & multi-tool agent platform that executes a statistically rigorous **\$0 2-way hybrid retrieval benchmark** between **Azure AI Search Free** (`F0`, 50 MB cap, HNSW + BM25 + RRF) and **Azure Cosmos DB for NoSQL Free** (`1,000 RU/s`, `25 GB`, DiskANN + `FullTextScore` BM25 + `ORDER BY RANK RRF`), ingests source runbooks from **Azure Blob Storage**, evaluates retrieval & groundedness with **10,000-resample bootstrap 95% CIs + paired significance tests**, and orchestrates live **F2 (`az-sql-analyst`) custom MCP tool calls** alongside grounded RAG citations.

---

## 1. End-to-End Spine Connection

- **F1 → F2 → F3 closed loop:**
  - **F1 (`az-llm-gateway`)** emitted live `GatewayEvent` v1 telemetry (`ttft_ms`, `tpot_ms`, `cost_estimate_usd`, `safety_verdict`, `outcome`).
  - **F2 (`az-sql-analyst`)** serves those 100 telemetry rows + SLO/pricing/budget tables on **Always-Free Azure SQL** (`sqldb-azsuite-analyst`) via a `sqlglot`-guarded **custom MCP v2 server** (`/mcp`).
  - **F3 (`az-rag-agent`)** indexes a 48-chunk Azure AI Systems SRE & FinOps runbook corpus (sourced from **Azure Blob Storage**) into **both** Azure AI Search Free and Cosmos DB NoSQL Free, and exposes a **multi-tool agent** that joins live F2 SQL metrics with cited F3 runbook remediation steps!

---

## 2. Hard Free-Tier Guardrails (Never Skip)

1. **Azure AI Search Free (`F0`):** Strictly `--sku free` (1 per subscription, **50 MB hard cap**, no Semantic Ranker paid charges; HNSW + BM25 + RRF native at **\$0**).
2. **Azure Cosmos DB for NoSQL Free:** Strictly `--enable-free-tier true` (1 per subscription, **1,000 RU/s + 25 GB lifetime free**), with `--capabilities EnableNoSQLVectorSearch EnableNoSQLFullTextSearch` and container throughput pinned to **400 RU/s** (never > 1,000 RU/s -> **\$0**).
3. **Azure Storage Account (`Standard_LRS`, Hot):** Used solely for the 48-chunk (~60 KB) corpus JSONL/Markdown source blobs (< \$0.01/mo, cleaned up on teardown).
4. **Zero Embedding API Cost + `D:\` Disk Hygiene:** Uses local ONNX `fastembed` (`BAAI/bge-small-en-v1.5`, 384-dim, ~67 MB quantized model) cached strictly under `D:\azure-project-suite\.cache\fastembed` so `C:` disk usage stays flat and embedding cost is **\$0**.
5. **Keyless / Key Vault Secret Discipline:** Keys stored in `kv-azsuite-rs04` (never committed or logged); Entra RBAC (`Search Index Data Contributor`, `Storage Blob Data Contributor`, Cosmos RBAC) enabled alongside Key Vault fallback.

---

## 3. Architecture & Build Phases

### Phase A: Local Corpus, Embeddings, Dual Retrievers & Multi-Tool Agent
1. Build 48-chunk SRE/FinOps technical corpus (`app/services/corpus.py`) across 6 categories (`gateway_sre`, `finops_routing`, `sql_security`, `azure_search_rag`, `cosmos_diskann`, `platform_observability`).
2. Build 384-dim embedder abstraction (`app/services/embeddings.py`): `bge-small-en-v1.5` (ONNX via `fastembed` on `D:\`) + fast deterministic `hash` embedder for zero-download unit tests.
3. Build unified retrieval adapters (`app/services/retrievers.py`):
   - `LocalDualRetriever` (in-memory Cosine + BM25 + RRF for fast CI/pytest)
   - `AzureSearchRetriever` (HNSW vector, BM25, Hybrid RRF via `azure-search-documents`)
   - `CosmosDiskANNRetriever` (DiskANN `VectorDistance`, `FullTextScore` BM25, `ORDER BY RANK RRF`, capturing exact `x-ms-request-charge` RU cost per query via `azure-cosmos`)
4. Build `MultiToolAgent` (`app/services/agent.py`) integrating F3 RAG retrieval + **F2 `az-sql-analyst` MCP/HTTP client** with inline citations (`[chunk_id]`, `[F2 SQL]`) and groundedness verification.
5. Build FastAPI service (`app/main.py`, `/livez`, `/readyz`, `/v1/retrieve`, `/v1/agent/ask`, `/v1/corpus/stats`) + full `pytest` suite.

### Phase B: 36-Query Paired Benchmark & Statistical Eval Harness
1. Curate 36 benchmark queries (`evals/rag_benchmark.json`): 12 `exact_code`, 12 `semantic_paraphrase`, 12 `hybrid_sre`.
2. Measure **Recall@3, Recall@5, MRR@5, nDCG@5, p50/p95 latency (ms), Cosmos RU/query, and RAG Groundedness / Citation Precision** (aligned with `azure-ai-evaluation` F1/groundedness scoring).
3. Compute **10,000-resample bootstrap 95% CIs** and **exact/paired permutation significance tests** (`evals/run_benchmark.py` → `evals/benchmark_report.md`).

### Phase C: Provision Free Azure Resources & Run Live 2-Way Benchmark
1. Provision in `rg-azsuite-free` (`eastus2`) via `scripts/setup_azure_f3_free.ps1`:
   - Blob Storage `stazsuiters04` (`Standard_LRS`, container `rag-corpus`)
   - Azure AI Search Free `srch-azsuite-rs04` (`--sku free`)
   - Cosmos DB NoSQL Free `cosmos-azsuite-rs04` (`--enable-free-tier true`, DiskANN + Full-Text Search, `400 RU/s` container)
2. Upload corpus to Blob Storage, index all 48 embedded chunks into **both** Azure AI Search Free and Cosmos DB Free (`scripts/ingest_azure_backends.py`).
3. Run the **live 36-query 2-way benchmark** across all 6 modes (`azure_search` × `{vector, bm25, hybrid_rrf}` vs. `cosmos_diskann` × `{vector, bm25, hybrid_rrf}`).
4. Verify **live multi-tool F3 + F2 agent** hitting live Azure AI Search / Cosmos DB AND live F2 `/mcp` over Always-Free Azure SQL!

### Phase D: Diagrams, Resource Audit & Cleanup
1. Generate visually verified 300-DPI PNG + SVG + Interactive HTML diagrams (`scripts/generate_diagrams.py`):
   - Style 2: Cloud Icon Clusters (`f3_cloud_icon_clusters`)
   - Style 3: ByteByteGo Illustrated Flow (`f3_bytebytego_flow`)
   - Style 5: Sequence Diagram (`f3_multitool_sequence` — Multi-Tool Agent orchestrating F3 RAG + F2 SQL MCP)
2. Verify via `@azure/mcp` (`search`, `cosmos`, `storage`) and `audit_azure_resources.ps1`, document findings in `docs/mcp-session-log.md`, and push to `main`.
