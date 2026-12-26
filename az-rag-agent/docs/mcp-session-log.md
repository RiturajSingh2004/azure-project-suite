# Project F3 (`az-rag-agent`) — Azure MCP & Live Benchmark Session Log

**Date:** 2026-12-26  
**Resource Group:** `rg-azsuite-free` (`Azure subscription 1`, `fd001dfd-4d41-4c8f-8339-db0fe8e21bc0`)

---

## 1. Live Documentation Grounding via `microsoft-learn` MCP
- Queried `microsoft_docs_search` for **Azure AI Search (Foundry IQ) Free (`F0`)** limits & Python hybrid search SDK (`HNSW + BM25 + RRF`, 50 MB cap, 1 free service/subscription, Entra RBAC `aadOrApiKey`).
- Queried `microsoft_docs_search` for **Azure Cosmos DB for NoSQL Lifetime Free Tier** (`enableFreeTier=true`, 1,000 RU/s, 25 GB) and exact **`ORDER BY RANK RRF(VectorDistance(...), FullTextScore(...))`** hybrid search requirements (`EnableNoSQLVectorSearch` + `EnableNoSQLFullTextSearch`, `RRF` disallowed in `SELECT` projection).

## 2. Provisioning & Real-World Azure Capacity Findings (`scripts/setup_azure_f3_free.ps1`)
- Registered `Microsoft.Storage`, `Microsoft.Search`, and `Microsoft.DocumentDB`.
- **Blob Storage (`stazsuiters04`, `eastus2`, `Standard_LRS`, TLS 1.2, public blob access disabled):** created container `rag-corpus`; uploaded `azsuite_runbooks_v1.jsonl` (`32.12 KB`, 48 chunks).
- **Azure AI Search Free (`srch-azsuite-rs04`, `SKU=free`, 50 MB cap):** `eastus2` returned `InsufficientResourcesAvailable` for shared Free slots; automated fallback provisioned cleanly in **`centralus`** (co-located with F2 `sql-azsuite-cus-rs04`), with `aadOrApiKey` + Entra RBAC (`Search Index Data Contributor`, `Search Service Contributor`).
- **Azure Cosmos DB NoSQL Free (`cosmos-azsuite-rs04`, `eastus2`):** provisioned with **`enableFreeTier: true`**, **`EnableNoSQLVectorSearch`**, **`EnableNoSQLFullTextSearch`**, and container `ragdb/chunks` capped at **400 RU/s** (<= 1,000 RU/s free limit) with `diskANN` vector index, `/embedding/*` excluded from range index, and `en-US` full-text index on `/content` & `/title`.
- Stored `storage-conn`, `search-api-key`, and `cosmos-key` in RBAC-only Key Vault `kv-azsuite-rs04`.

## 3. Verification via `@azure/mcp` (`--read-only`)
- `search` → `search_service_list`: confirmed `["srch-azsuite-rs04"]`.
- `search` → `search_index_get(service="srch-azsuite-rs04", index="azsuite-rag-hnsw")`: verified all 8 fields including `tags: Collection(Edm.String)` and `embedding: Collection(Edm.Single)`.
- `search` → `search_index_query`: observed `@azure/mcp` automatically attempts an integrated vectorizer query when a vector field exists without a server-side vectorizer (returns `InvalidVectorQuery`), confirming why external \$0 `bge-small-en-v1.5` embeddings query directly via `azure-search-documents` `VectorizedQuery`.
- `storage` → `storage_blob_container_get(account="stazsuiters04")`: verified container `rag-corpus` (`Unlocked`, `Available`).

## 4. Live 2-Way Benchmark & F3+F2 Multi-Tool Verification
- Indexed all **48/48** 384-dim `BAAI/bge-small-en-v1.5` chunks into both `azsuite-rag-hnsw` (`6.8s`) and `ragdb/chunks` (`27.3s`).
- Live 36-query benchmark (`evals/benchmark_report.md`):
  - `azure_search:hybrid_rrf`: **91.3% nDCG@5**, **83.3% R@5**, **98.1% MRR@5**, **281.1 ms p95**.
  - `cosmos_diskann:hybrid_rrf`: **89.8% nDCG@5**, **79.2% R@5**, **98.1% MRR@5**, **2,674.2 ms p95**, **20.86 RU** (`4.59 RU` vector-only DiskANN).
  - Paired permutation test confirmed statistically significant hybrid latency advantage for AI Search Free (`+2,190.7 ms`, $p < 0.0001$) with statistically indistinguishable ranking quality (`nDCG@5` delta `-1.47 pp`, $p = 0.1493$).
- Verified live **F3 + F2 Multi-Tool Agent** returning BOTH live Always-Free Azure SQL rows (`fast: avg_ttft_ms=168.33 within_slo`, `strong: 171.5 within_slo` cited as `[F2-SQL]`) AND grounded RAG runbook chunks (`[gw-01, gw-02, gw-07]`) with **100% groundedness**.
