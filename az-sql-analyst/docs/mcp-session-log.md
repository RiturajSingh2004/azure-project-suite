# F2 Azure MCP & Cloud Operations Session Log

| Date | MCP Server / Tool | Goal | Finding / Lesson |
|---|---|---|---|
| 2026-12-26 | `microsoft-learn` (`microsoft_docs_search`) | Confirm exact Always-Free Azure SQL Serverless CLI flags | Verified `--use-free-limit true --free-limit-exhaustion-behavior AutoPause` guarantees `$0` overages (pauses until next month when 100k vCore-s expire). |
| 2026-12-26 | `az rest` (SQL Capabilities API) | Resolve `RegionDoesNotAllowProvisioning` in `eastus2` | Subscription throttles new SQL logical servers in `eastus2` & `westus2`; selected **`centralus`** (`Available`, closest US region to `eastus2`). |
| 2026-12-26 | `az sql db show` + `scripts/load_azure_sql.py` | Provision & seed `sqldb-azsuite-analyst` with least-privilege DB user | Confirmed `GP_S_Gen5_2`, `useFreeLimit=True`, `exhaustionBehavior=AutoPause`, `32 GB`, loaded `100` `GatewayEvent` v1 rows (`40` real F1 live events + `60` replay rows) + 3 reference tables, and proved `sql_analyst_ro` (`db_datareader`) is denied `DELETE` at the database permission layer. |
| 2026-12-26 | Custom F2 MCP Server (`az-sql-analyst-mcp`) | Live end-to-end Text-to-SQL & injection verification against Always-Free Azure SQL | Verified `list_tables`, `run_readonly_sql`, and `ask_analyst` executing cross-table JOINs & CTEs live on Azure SQL Serverless while blocking 100% of adversarial SQL injections. |
