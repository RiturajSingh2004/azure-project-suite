# Workspace Handoff — `d:\azure-project-suite`

**Origin conversation:** [Planning, F1 local build & Azure MCP setup](conversation://7799dcc3-8b09-4ac7-861a-651d7b884684)  
**F1 & F2 completion conversation:** [F1 Live Deployment, Diagrams & F2 Always-Free SQL Analyst](conversation://67000897-9b90-4708-803e-ca6c9fadb075)  
**Last updated:** 2026-12-26

---

## What Is Already Completed & Verified

1. **Master Architecture (6 Free + 2 Paid):** [README.md](README.md) & permanent post-project diagram rule codified in [GEMINI.md](GEMINI.md).
2. **Canonical Spine Contract:** [shared/schemas/gateway_event.py](shared/schemas/gateway_event.py) (`GatewayEvent` v1 with `ttft_ms`, `tpot_ms`, `prompt_sha256`, `cost_estimate_usd`, `safety_verdict`, `dataset_tag`).
3. **Azure CLI & MCP Control Plane Live & Verified:**
   - Subscription pinned: `Azure subscription 1` (`fd001dfd-4d41-4c8f-8339-db0fe8e21bc0`), RG `rg-azsuite-free`.
   - Regions: **`eastus2`** for shared foundations (Log Analytics `0.1 GB/day`, App Insights, UAMI, Key Vault RBAC, ACA Consumption); **`centralus`** for Azure SQL Serverless Free (verified via SQL Capabilities API because `eastus2`/`westus2` had subscription provisioning limits for new SQL logical servers).
   - Both **`azure`** (`@azure/mcp`, `--read-only`, `--mode namespace`) and **`microsoft-learn`** (`https://learn.microsoft.com/api/mcp`) verified live.
4. **F1 (`az-llm-gateway`) — 100% COMPLETE, Live-Verified, Diagrammed, & Active Endpoints Cleaned Up:**
   - Repo & CI/GHCR: `.github/workflows/f1-build-push.yml` (`12 passed`, `ruff` clean, public `ghcr.io/riturajsingh2004/az-llm-gateway:v1`, `:latest`, `:sha-9993ba7`).
   - Verified live on ACA (`minReplicas=0`, `maxReplicas=2`): `401` auth guard, `/livez`, `/readyz`, `fast`/`strong`, SSE streaming (`ttft_ms=5`, `tpot_ms=5.207`), 18-request true-concurrent burst (`200: 13, 429: 5`), keyless Entra Content Safety `F0` + live fail-open `error_bypass`, and live KQL telemetry via `@azure/mcp`.
   - Exported **40 live Azure F1 `GatewayEvent` v1 records** to `data/local/f1_azure_events_live.jsonl` (gitignored, used as F2's live spine).
   - Generated & visually verified 3 diagrams in [az-llm-gateway/docs/diagrams/](az-llm-gateway/docs/diagrams/) (`f1_cloud_icon_clusters`, `f1_bytebytego_flow`, `f1_sequence_lifecycle`).
   - Active F1 endpoints (`az-llm-gateway`, `cs-azsuite-free`) deleted via `cleanup_f1_endpoints.ps1`; \$0 idle shared foundations retained in `rg-azsuite-free`.
5. **F2 (`az-sql-analyst`) — 100% COMPLETE, Live-Verified on Always-Free Azure SQL, & Diagrammed:**
   - Plan & Docs: [az-sql-analyst/plan.md](az-sql-analyst/plan.md), [az-sql-analyst/README.md](az-sql-analyst/README.md), [az-sql-analyst/docs/mcp-session-log.md](az-sql-analyst/docs/mcp-session-log.md).
   - Guarded Text-to-SQL (`sqlglot` T-SQL AST validator) + dual backend (SQLite dev/CI transpiler + Always-Free Azure SQL via `pyodbc`/`python-tds` with exponential backoff on serverless resume codes `40613`/`40197`/`40501`) + custom read-only **MCP SDK v2 `MCPServer`** mounted at `/mcp` (`list_tables`, `describe_table`, `validate_sql`, `run_readonly_sql`, `ask_analyst`).
   - **Tests & Lint:** `uv run ruff check . ../shared` clean; `uv run pytest -v` (**24 passed**).
   - **Statistical Evals ([az-sql-analyst/evals/eval_report.md](az-sql-analyst/evals/eval_report.md)):** 30-question benchmark (24 analytical + 6 adversarial injections):
     - `baseline_rule`: 41.7% EX (95% CI `[20.8%, 62.5%]`), 100% (6/6) injection block.
     - `schema_linked_repair`: **95.8% EX** (95% CI `[87.5%, 100.0%]`), **+54.2 pp** paired delta (95% CI `[+33.3, +75.0]`), exact paired McNemar **$p = 0.000244$** (`b=0, c=13`), 100% (6/6) injection block.
   - **Always-Free Azure SQL (`centralus`, in `rg-azsuite-free`):**
     - Server `sql-azsuite-cus-rs04.database.windows.net` (TLS 1.2) + DB `sqldb-azsuite-analyst` (`GP_S_Gen5_2`, **`useFreeLimit: true`**, **`freeLimitExhaustionBehavior: AutoPause`**, 60 min auto-pause delay, 32 GB max).
     - Secrets in `kv-azsuite-rs04`: `azsql-admin-password`, `azsql-ro-password`.
     - Seeded 4 tables (`dbo.gateway_events` = 100 rows incl. 40 live F1 events, `dbo.model_pricing_catalog` = 7, `dbo.service_slos` = 2, `dbo.daily_cost_budgets` = 10); created least-privilege `sql_analyst_ro` (`db_datareader` ONLY) and proved DB-level `DELETE` is **DENIED**; verified live FastAPI `/readyz`, `/v1/ask` JOINs/CTEs, and custom MCP `ask_analyst` + `run_readonly_sql` injection block over TLS 1.2.
   - Generated & visually verified 3 diagrams in [az-sql-analyst/docs/diagrams/](az-sql-analyst/docs/diagrams/) (`f2_cloud_icon_clusters`, `f2_bytebytego_flow`, `f2_erd_schema`).
6. **F3 (`az-rag-agent`) — 100% COMPLETE, Live-Verified 2-Way Vector Benchmark, Multi-Tool F2+F3 Agent, & Diagrammed:**
   - Plan & Docs: [az-rag-agent/plan.md](az-rag-agent/plan.md), [az-rag-agent/README.md](az-rag-agent/README.md), [az-rag-agent/docs/mcp-session-log.md](az-rag-agent/docs/mcp-session-log.md).
   - **Live Free-Tier Azure Stack (`rg-azsuite-free`):**
     - Blob Storage `stazsuiters04` (`eastus2`, `Standard_LRS`, container `rag-corpus`, `azsuite_runbooks_v1.jsonl` 32.12 KB / 48 chunks).
     - Azure AI Search Free `srch-azsuite-rs04` (`centralus`, `SKU=free`, 50 MB cap, `azsuite-rag-hnsw`, HNSW cosine + English Lucene BM25 + RRF, Entra RBAC + KV `search-api-key`).
     - Cosmos DB NoSQL Free `cosmos-azsuite-rs04` (`eastus2`, `enableFreeTier=true`, 1,000 RU/s, 25 GB, `EnableNoSQLVectorSearch` + `EnableNoSQLFullTextSearch`, `ragdb/chunks` capped at `400 RU/s`, DiskANN + Full-Text BM25 + `ORDER BY RANK RRF`, KV `cosmos-key`).
     - Zero-cost local 384-dim neural embeddings (`BAAI/bge-small-en-v1.5`, ONNX cached on `D:\azure-project-suite\.cache\fastembed`).
   - **Live 36-Query 2-Way Benchmark ([az-rag-agent/evals/benchmark_report.md](az-rag-agent/evals/benchmark_report.md)):**
     - `azure_search:hybrid_rrf`: **91.3% nDCG@5**, **83.3% R@5**, **98.1% MRR@5**, **281.1 ms p95**, **100% groundedness**.
     - `cosmos_diskann:hybrid_rrf`: **89.8% nDCG@5**, **79.2% R@5**, **98.1% MRR@5**, **2,674.2 ms p95**, **20.86 RU** (`4.59 RU` pure DiskANN vector; identical `88.5%` vector-only nDCG@5 parity).
     - Paired 10,000-permutation test: AI Search Free is ~9x faster on cross-partition hybrid RRF (`+2,190.7 ms`, $p < 0.0001$), with statistically equivalent ranking quality (`nDCG@5` delta `-1.47 pp`, $p = 0.1493$), while Cosmos Free offers 500x more free storage (`25 GB` vs `50 MB`) and co-located operational JSON state.
   - **Tests & Lint:** `uv run ruff check .` clean; `uv run pytest -v` (**7 passed**).
   - **Diagrams:** Generated & visually verified 3 diagrams in [az-rag-agent/docs/diagrams/](az-rag-agent/docs/diagrams/) (`f3_cloud_icon_clusters`, `f3_bytebytego_flow`, `f3_multitool_sequence`).
7. **F4 (`streamlab`) — 100% COMPLETE, Live-Verified on Redpanda + Delta Lake (`D:\`), & Diagrammed:**
   - Plan & Report: [streamlab/plan.md](streamlab/plan.md), [streamlab/README.md](streamlab/README.md), [streamlab/docs/pipeline_report.md](streamlab/docs/pipeline_report.md).
   - **Live Redpanda + Event-Time Stream Engine:** Replayed `576` validated `GatewayEvent` v1 records (`40` real live F1 Azure events + `500` multi-window/burst/OOO + `16` late + `20` duplicates) over live Docker Redpanda (`localhost:19092`, 3 route-keyed partitions); proved **per-partition 30s watermarks**, **mid-stream crash recovery** from `stream_state.json` (`30/30` duplicates caught, `0` double-counted), `26` 1m tumbling KPI windows (`gateway.kpis.1m`), `6` 5m sliding SLO alerts, and `16/16` late events routed to `gateway.events.late`.
   - **Medallion Delta Lake on `D:\`:** Bronze (`576` partitioned) -> Silver ACID time-travel (`v0=444` -> `v3=556` unique) -> Gold (`26` KPI windows + `13` FinOps datasets + `556`-row `router_training_features.parquet` feeding **F5**).
   - **Exact Stream-vs-Batch Reconciliation:** `540 == 540` on-time events (`0` drift) and `\$0.511522 == \$0.511522` (`\$0.000000` drift). Redpanda container torn down cleanly (`0` idle RAM).
   - **Tests & Lint:** `uv run ruff check .` clean; `uv run pytest -v` (**3 passed, 0 warnings**).
   - **Diagrams:** Generated & visually verified 3 diagrams in [streamlab/docs/diagrams/](streamlab/docs/diagrams/) (`f4_cloud_icon_clusters`, `f4_bytebytego_flow`, `f4_streaming_pipeline`).
8. **F5 (`lakehouse-router-ds`) — 100% COMPLETE, MLflow-Logged, Calibrated, Pareto-Verified, Databricks-Exported, & Diagrammed:**
   - Plan & Report: [lakehouse-router-ds/plan.md](lakehouse-router-ds/plan.md), [lakehouse-router-ds/README.md](lakehouse-router-ds/README.md), [lakehouse-router-ds/docs/router_eval_report.md](lakehouse-router-ds/docs/router_eval_report.md).
   - **Data & Models:** Anchored to `556` F4 Gold Parquet rows + `1,200` multi-domain prompts (`60/20/20` group split by `prompt_sha256`, zero leakage). Compared `logreg` (AUC `0.8363`, Brier `0.1566`, ECE `0.0715`), `lightgbm` (AUC `0.8287`, Brier `0.1589`, **ECE `0.0388`**), and `embedding_mlp` over 384-dim `bge-small-en-v1.5` (AUC `0.8357`, **Brier `0.1555`**, PR-AUC `0.7191`, ECE `0.0459`), all logged in local **MLflow 3.19** on `D:\`.
   - **Cost-Quality Pareto & P2 Artifact:** LightGBM (Platt, $\tau^*=0.46$) retains **`95.1%` quality** (`88.3%` vs `92.9%` Always-Strong) at **`-44.4%` lower inference cost** (`\$1.06/1k` vs `\$1.91/1k`), exported to `models/calibrated_router.joblib` + [router_manifest.json](lakehouse-router-ds/models/router_manifest.json) for **P2**.
   - **SHAP & DS Figures:** Top SHAP drivers (`constraint_count=1.273`, `prompt_chars=0.491`, `sentence_count=0.405`, `code_token_ratio=0.378`); rendered 3 high-DPI DS plots (`f5_calibration_reliability.png`, `f5_shap_importance.png`, `f5_pareto_frontier.png`).
   - **Databricks Free Export Pack:** [f5_router_lakehouse_notebook.py](lakehouse-router-ds/databricks/f5_router_lakehouse_notebook.py), [lakeflow_medallion.sql](lakehouse-router-ds/databricks/lakeflow_medallion.sql), [sql_warehouse_queries.sql](lakehouse-router-ds/databricks/sql_warehouse_queries.sql).
   - **Tests & Lint:** `uv run ruff check .` clean; `uv run pytest -v` (**2 passed**).
   - **Diagrams:** Generated & visually verified 3 diagrams in [lakehouse-router-ds/docs/diagrams/](lakehouse-router-ds/docs/diagrams/) (`f5_cloud_icon_clusters`, `f5_bytebytego_flow`, `f5_ml_pipeline`).
9. **F6 (`az-platform-iac`) — 100% COMPLETE (ALL 6 FREE-TRACK PROJECTS F1–F6 FINISHED!), Live-Verified `what-if` & 8/8 Compliance Audit, & Diagrammed:**
   - Plan & Docs: [az-platform-iac/plan.md](az-platform-iac/plan.md), [az-platform-iac/README.md](az-platform-iac/README.md), [az-platform-iac/docs/live_ops_audit_report.md](az-platform-iac/docs/live_ops_audit_report.md), [az-platform-iac/docs/adr-001-entra-pim-vs-oidc-approval.md](az-platform-iac/docs/adr-001-entra-pim-vs-oidc-approval.md), [az-platform-iac/docs/mcp-session-log.md](az-platform-iac/docs/mcp-session-log.md).
   - **Modular Bicep (`Bicep CLI v0.50.24`):** `infra/main.bicep` (5 modules: `observability`, `security_identity`, `aca_environment`, `sql_free`, `rag_free`) + `infra/policies/free_track_guardrails.bicep` -> `az bicep build` & `az bicep lint` **0 errors, 0 warnings**; live `az deployment group what-if` on `rg-azsuite-free` **Succeeded** (`0` destructive deletes).
   - **Zero-Secret GitHub OIDC & Weekly Drift:** `.github/workflows/f6-bicep-whatif-drift.yml` (`azure/login@v3` + `azure/bicep-deploy@v2` `providerNoRbac`), `scripts/setup_github_oidc.ps1`, and ADR-001 documenting \$0 OIDC approval gates vs paid Entra ID P2 PIM.
   - **Read-Only Ops & Drift Compliance Auditor:** `uv run python -m ops_agent.auditor` audited all **12 live resources** in `rg-azsuite-free` -> **8/8 controls PASS (0 FAIL)** + inherited policies `sys.mfa-delete` & `sys.blockwesteurope` verified via `@azure/mcp`.
   - **Tests & Lint:** `uv run ruff check .` clean; `uv run pytest -v` (**10 passed**).
   - **Diagrams:** Generated & visually verified 3 diagrams in [az-platform-iac/docs/diagrams/](az-platform-iac/docs/diagrams/) (`f6_cloud_icon_clusters`, `f6_bytebytego_flow`, `f6_oidc_whatif_sequence`).

---

## Current Live Azure Inventory (`rg-azsuite-free` — \$0 Idle, 8/8 Audit PASS)

- Shared foundations (`eastus2`): `law-azsuite-free` (`0.1 GB/day`), `appi-azsuite-free`, `uami-llm-gateway`, `kv-azsuite-rs04`, `cae-azsuite-free`.
- F2 Always-Free SQL (`centralus`): `sql-azsuite-cus-rs04` + `sqldb-azsuite-analyst` (`AutoPause`).
- F3 Free Vector & Blob Stack: `stazsuiters04` (`eastus2`, `Standard_LRS`), `srch-azsuite-rs04` (`centralus`, `SKU=free`), `cosmos-azsuite-rs04` (`eastus2`, `enableFreeTier=true`, `400 RU/s`).

---

## Exact Next Steps (Paid Track — Strict `rg-azsuite-paid` Isolation)

All **6 Free-Track projects (F1–F6)** are 100% complete, live-verified, tested, diagrammed, and pushed!
- **Optional Paid Track (requires explicit user go-ahead & bounded budget window):**
  1. **P1 (`az-lakehouse-cloud`):** Event Hubs Standard (Kafka endpoint) → ADLS Gen2 → Azure Databricks Auto Loader / Unity Catalog + Azure Data Factory inside isolated `rg-azsuite-paid` (with bounded-session teardown script).
  2. **P2 (`az-mlops-router-gpu`):** Private VNet + Private Link + ACR + AKS Workload Identity + GPU/vLLM + Azure ML serving F5's `calibrated_router.joblib` (`tau*=0.46`) with quantitative self-hosted vs. managed API break-even curve.
