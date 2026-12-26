# Project F2: `az-sql-analyst` — Guarded Text-to-SQL + Custom Read-Only SQL MCP Server on Always-Free Azure SQL

**Track:** Free (`rg-azsuite-free`, `eastus2`)  
**Roles targeted:** AI Engineer · AI Systems Engineer · Data Scientist  
**Primary objective:** Build a production-style, read-only Text-to-SQL analytics engine over **Always-Free Azure SQL Serverless** (`100,000 vCore-s/mo`, `32 GB`, hard **`AutoPause`** on monthly limit), expose it as a **custom Streamable HTTP MCP server** (`fastmcp` / `mcp`) so agents and F3 can query live warehouse data safely, and evaluate SQL generation strategies with **rigorous Data Science statistics** (bootstrap 95% CIs + paired McNemar's test).

---

## 1. End-to-End Spine Connection

- **Ingests F1's canonical `GatewayEvent` v1 telemetry** (`shared/schemas/gateway_event.py` — starting with the **40 real live Azure F1 events** exported to `data/local/f1_azure_events_live.jsonl` plus synthetic/replay traces) into `dbo.gateway_events`.
- **Combines with a clean relational analytics dataset** (e.g., `dbo.model_pricing_catalog` + `dbo.service_slos` + `dbo.daily_cost_budgets`) so analytical joins, window functions, p95 latency rollups, and cost-per-route queries mirror real AI Systems FinOps / Observability workloads.
- **Exposes a read-only SQL MCP server** (`list_tables`, `describe_table`, `validate_sql`, `run_readonly_sql`, `ask_analyst`) that F3 (`az-rag-agent`) will call as a live tool!

---

## 2. Architecture & Safety Guardrails

```
  User / Antigravity / F3 Agent
          |
          +--> FastAPI HTTP API (/livez, /readyz, /v1/sql/validate, /v1/sql/query, /v1/ask)
          +--> Custom Streamable HTTP MCP Server (/mcp)
                     |
                     v
       +------- SQL Guardrail Pipeline (sqlglot T-SQL AST) -------+
       | 1. Parse T-SQL AST (single statement only; no `;` chains) |
       | 2. Allow ONLY SELECT / WITH (CTE) statements              |
       | 3. Block DDL/DML/EXEC/INTO/xp_/sp_/OPENROWSET/WAITFOR     |
       | 4. Table allowlist enforcement (dbo.gateway_events, etc.) |
       | 5. Automatic TOP (N) row cap injection (default 100)      |
       | 6. Query timeout (15s) + read-only DB user / role         |
       +-----------------------------------------------------------+
                     |
        +------------+------------+
        |                         |
        v (Local / CI tests)      v (Cloud Free Track)
   SQLite Adapter         Always-Free Azure SQL Serverless (eastus2)
   (zero cloud cost       sql-azsuite-rs04 / sqldb-azsuite-analyst
    for fast pytest &     GeneralPurpose Gen5 Serverless (2 vCore max)
    50-query eval suite)  --use-free-limit true
                          --free-limit-exhaustion-behavior AutoPause
```

---

## 3. Hard Free-Tier Guardrails (Never Skip)

1. **Always-Free limit behavior = `AutoPause`:** Created strictly with `--use-free-limit true --free-limit-exhaustion-behavior AutoPause` (pauses until next month if 100k vCore-s expire — **\$0 overages guaranteed**).
2. **Fixed 15-minute idle auto-pause:** Never leave SSMS / VS Code MSSQL / idle connection pools open when done.
3. **Resilient connection retries:** Because serverless auto-resume takes ~15–45 s on first query after pause, the DB client implements exponential backoff retry on transient resume errors (`40613`, `40197`, `40501`).
4. **Least-privilege DB role:** App connects using a dedicated **`db_datareader`-only** login/user (no `db_owner`, no `INSERT`/`UPDATE`/`DELETE`/`DROP` even if an attacker bypassed the AST guard — defense in depth!).

---

## 4. Build Phases

### Phase A: Local Guarded SQL Engine, Schema, & Custom MCP Server (Zero Cloud Cost)
1. Initialize `az-sql-analyst/` with `uv` (`fastapi`, `uvicorn`, `sqlglot`, `pydantic`, `pydantic-settings`, `mcp`, `pyodbc`/`pymssql` or `mssql-python`, `scipy`, `numpy`; dev: `pytest`, `ruff`).
2. Build **T-SQL AST Guard** (`app/services/sql_guard.py`) using `sqlglot`:
   - Rejects multi-statement batches, DDL/DML (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `EXEC`, `MERGE`, `TRUNCATE`, `INTO`), system stored procs (`xp_*`, `sp_*`), and non-allowlisted tables.
   - Injects `TOP (max_rows)` cap automatically on un-capped `SELECT` queries.
3. Build **Dual Backend Repository** (`app/services/db.py`):
   - `sqlite` backend (fast, zero-cost local dev & CI, loads `data/local/f1_azure_events_live.jsonl` + seed catalog tables with automatic T-SQL → SQLite transpilation via `sqlglot.transpile(..., read="tsql", write="sqlite")`).
   - `azure_sql` backend (T-SQL on Always-Free Azure SQL with serverless auto-resume retry logic).
4. Build **Text-to-SQL Planner** (`app/services/analyst.py`):
   - Supports `rule_based` (deterministic baseline for offline/mock eval comparison), `few_shot_llm` (OpenAI-compatible / Foundry), and `schema_linked_repair` (schema pruning + 1-shot AST/execution error repair loop).
5. Build **Custom Read-Only MCP Server** (`app/mcp_server.py`) exposing:
   - `list_tables()`, `describe_table(table_name)`, `validate_sql(sql)`, `run_readonly_sql(sql, max_rows=50)`.
6. Build **FastAPI service** (`/livez`, `/readyz`, `/v1/tables`, `/v1/sql/validate`, `/v1/sql/query`, `/v1/ask`) + comprehensive `pytest` suite (including adversarial SQL injection tests!).

### Phase B: Statistical Evaluation Harness (Data Science Rigor)
1. Curate a **30-question gold benchmark** (`evals/gold_benchmark.json`) spanning aggregations, CTEs, joins across `gateway_events` + `model_pricing_catalog` + `service_slos`, streaming TTFT/TPOT SLOs, safety verdicts, and adversarial injection prompts.
2. Compare **Strategy A (`baseline_prompt` / `rule_based`)** vs. **Strategy B (`schema_linked_repair`)** on:
   - Execution Accuracy (EX) — result-set equivalence against gold SQL
   - Valid-SQL Rate & Guardrail Rejection Precision (100% block rate on adversarial injections)
   - Latency & Token Cost
3. Compute **10,000-resample bootstrap 95% confidence intervals** and **exact paired McNemar's test** ($p$-value) in `evals/run_eval.py`, outputting `evals/eval_report.md`.

### Phase C: Provision Always-Free Azure SQL Serverless (`rg-azsuite-free`, `eastus2`)
1. Register `Microsoft.Sql`, create logical server `sql-azsuite-rs04` + Always-Free database `sqldb-azsuite-analyst` (`--use-free-limit true --free-limit-exhaustion-behavior AutoPause`).
2. Store credentials in `kv-azsuite-rs04`, create `db_datareader`-only app user, load `dbo.gateway_events` (from our real 40 F1 Azure events + replay batch) + catalog tables.
3. Verify `useFreeLimit: true` and `AutoPause` via `azure` MCP (`sql` namespace) and log everything in `az-sql-analyst/docs/mcp-session-log.md`.

### Phase D: Containerize, Deploy (Optional / Bounded), & Connect MCP
1. Test `az-sql-analyst` live against Always-Free Azure SQL (including auto-resume behavior).
2. Verify custom MCP server tool calls end-to-end.
3. Record all findings, eval report, and audit check (`scripts/audit_azure_resources.ps1`).
