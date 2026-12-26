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

---

## Current Live Azure Inventory (`rg-azsuite-free` — \$0 Idle)

- Shared foundations (`eastus2`): `law-azsuite-free` (`0.1 GB/day`), `appi-azsuite-free`, `uami-llm-gateway`, `kv-azsuite-rs04`, `cae-azsuite-free`.
- F2 Always-Free SQL (`centralus`): `sql-azsuite-cus-rs04` + `sqldb-azsuite-analyst` (`AutoPause`, auto-pauses when idle; kept live so **F3 `az-rag-agent`** can invoke F2's SQL MCP tool, or removable anytime via `az sql server firewall-rule delete` / `az sql db delete`).

---

## Exact Next Steps (Resume Here in `d:\azure-project-suite`)

1. **Start F3 (`az-rag-agent`) — \$0 2-Way Vector Retrieval Benchmark + Multi-Tool Foundry/MCP Agent:**
   - Provision **Azure AI Search Free** (`F0`, 50 MB cap, HNSW+BM25) + **Cosmos DB NoSQL Free** (1,000 RU/s, 25 GB, DiskANN+BM25) + Blob Storage in `rg-azsuite-free` (`eastus2`).
   - Run a paired retrieval benchmark (Recall@k, MRR, nDCG@10, p95 latency, 10k bootstrap 95% CIs, paired significance test) across both backends using **Azure AI Evaluation SDK** metrics.
   - Build a multi-tool agent that queries **both** F3's RAG index and **F2's custom `/mcp` SQL analyst** over Streamable HTTP, then generate F3's mandatory Style 2, Style 3, and suitable 3rd diagram.
