# F2: `az-sql-analyst` — Guarded Text-to-SQL + Custom Read-Only SQL MCP Server

Guarded T-SQL analytics engine and custom **Streamable HTTP MCP server** (`mcp` SDK v2 `MCPServer`) running over **Always-Free Azure SQL Serverless** (`useFreeLimit=true`, hard `AutoPause`) and local SQLite (for zero-cost CI and 30-question statistical evaluations).

## Key Capabilities
- **Shared F1 Telemetry Spine:** Loads the **40 real live Azure F1 `GatewayEvent` v1** records + 60 deterministic benchmark/replay rows (`100` rows total) into `dbo.gateway_events` alongside `dbo.model_pricing_catalog`, `dbo.service_slos`, and `dbo.daily_cost_budgets`.
- **Defense-in-Depth SQL Guardrails:**
  1. `sqlglot` T-SQL AST validator ([sql_guard.py](app/services/sql_guard.py)): single `SELECT`/`WITH` statement only, blocks DDL/DML/`EXEC`/`SELECT INTO`/`xp_*`/`sp_*`/cross-DB/system catalogs, enforces table allowlist, and automatically injects/clamps `TOP (N)`.
  2. Least-privilege database login (`sql_analyst_ro` in `db_datareader` only — DB-level `DELETE` verified denied).
  3. Serverless auto-resume exponential backoff retries on transient codes (`40613`, `40197`, `40501`).
- **Custom Read-Only MCP Server ([mcp_server.py](app/mcp_server.py)):** Exposes `list_tables`, `describe_table`, `validate_sql`, `run_readonly_sql`, and `ask_analyst` (mounted at `/mcp` and runnable standalone over Streamable HTTP) for agentic consumers like F3 (`az-rag-agent`).
- **Statistical Evaluation Rigor ([eval_report.md](evals/eval_report.md)):** Compares `baseline_rule` (41.7% analytical EX) vs. `schema_linked_repair` (**95.8% analytical EX**, **+54.2 pp**, 10,000-resample bootstrap 95% CI `[+33.3, +75.0]`, exact paired McNemar **$p = 0.000244$**, **100% 6/6** injection block rate).

## System Architecture & ERD Diagrams

Generated programmatically via [scripts/generate_diagrams.py](scripts/generate_diagrams.py) (300-DPI PNG + SVG + Interactive HTML):

- **Style 2 — Cloud Icon Clusters:** [PNG](docs/diagrams/f2_cloud_icon_clusters.png) · [SVG](docs/diagrams/f2_cloud_icon_clusters.svg) · [Interactive HTML](docs/diagrams/f2_cloud_icon_clusters.html)
- **Style 3 — ByteByteGo Illustrated Icon Flow:** [PNG](docs/diagrams/f2_bytebytego_flow.png) · [SVG](docs/diagrams/f2_bytebytego_flow.svg) · [Interactive HTML](docs/diagrams/f2_bytebytego_flow.html)
- **Style 7 — ERD / Database Schema:** [PNG](docs/diagrams/f2_erd_schema.png) · [SVG](docs/diagrams/f2_erd_schema.svg)

![F2 Cloud Icon Clusters](docs/diagrams/f2_cloud_icon_clusters.png)

![F2 ByteByteGo Illustrated Flow](docs/diagrams/f2_bytebytego_flow.png)

![F2 Azure SQL ERD Schema](docs/diagrams/f2_erd_schema.png)

## Quickstart

```powershell
cd d:\azure-project-suite\az-sql-analyst
uv sync
uv run ruff check . ../shared
uv run pytest -v
uv run python evals/run_eval.py
uv run uvicorn app.main:app --reload --port 8081
```
