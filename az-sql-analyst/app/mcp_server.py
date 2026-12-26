from __future__ import annotations

import json
from typing import Any

from mcp.server.mcpserver import MCPServer

from app.config import Settings, get_settings
from app.services.analyst import StrategyName, TextToSQLAnalyst
from app.services.db import DatabaseExecutionError, SQLDatabaseService
from app.services.sql_guard import SQLGuard


def build_mcp_server(
    settings: Settings | None = None,
    db: SQLDatabaseService | None = None,
    guard: SQLGuard | None = None,
    analyst: TextToSQLAnalyst | None = None,
) -> MCPServer:
    """Create the custom read-only SQL Analyst MCP server (Streamable HTTP / stdio)."""
    cfg = settings or get_settings()
    db_svc = db or SQLDatabaseService(cfg)
    guard_svc = guard or SQLGuard(cfg.allowed_tables, default_max_rows=cfg.sql_max_rows)
    analyst_svc = analyst or TextToSQLAnalyst(cfg, db_svc, guard_svc)

    mcp = MCPServer(
        name="az-sql-analyst-mcp",
        instructions=(
            "Read-only Azure SQL / SQLite analytics MCP server over F1 GatewayEvent v1 "
            "telemetry, model pricing catalog, service SLOs, and FinOps daily budgets. "
            "All SQL is strictly AST-validated via sqlglot (single SELECT/WITH only, TOP-capped)."
        ),
    )

    @mcp.tool()
    def list_tables() -> str:
        """List all allowlisted read-only analytics tables with row counts and descriptions."""
        tables = db_svc.list_tables()
        payload = [
            {
                "table": f"{t.schema_name}.{t.table_name}",
                "row_count": t.row_count,
                "description": t.description,
                "column_count": len(t.columns),
            }
            for t in tables
        ]
        return json.dumps({"backend": db_svc.backend, "tables": payload}, indent=2)

    @mcp.tool()
    def describe_table(table_name: str) -> str:
        """Return exact column names, T-SQL types, nullability, and descriptions for an allowlisted table."""
        clean = table_name.lower().removeprefix("dbo.")
        for t in db_svc.list_tables():
            if t.table_name.lower() == clean:
                return t.model_dump_json(indent=2)
        return json.dumps(
            {
                "error": f"Table '{table_name}' is not in the allowlist.",
                "allowed_tables": list(cfg.allowed_tables),
            }
        )

    @mcp.tool()
    def validate_sql(sql: str, max_rows: int = 100) -> str:
        """Validate a T-SQL query against the read-only sqlglot AST guard without executing it."""
        res = guard_svc.validate_and_rewrite(sql, max_rows=max_rows)
        return json.dumps(
            {
                "valid": res.valid,
                "safe_tsql": res.safe_tsql,
                "tables_referenced": list(res.tables_referenced),
                "row_limit_injected": res.row_limit_injected,
                "reason": res.reason,
            },
            indent=2,
        )

    @mcp.tool()
    def run_readonly_sql(sql: str, max_rows: int = 50) -> str:
        """Validate and execute a single read-only T-SQL SELECT/WITH query with automatic TOP cap."""
        res = guard_svc.validate_and_rewrite(sql, max_rows=max_rows)
        if not res.valid or not res.safe_tsql:
            return json.dumps({"ok": False, "blocked": True, "reason": res.reason}, indent=2)
        try:
            cols, rows, elapsed = db_svc.execute_readonly(res.safe_tsql)
            return json.dumps(
                {
                    "ok": True,
                    "backend": db_svc.backend,
                    "safe_tsql": res.safe_tsql,
                    "columns": cols,
                    "row_count": len(rows),
                    "execution_ms": elapsed,
                    "rows": rows,
                },
                indent=2,
                default=str,
            )
        except DatabaseExecutionError as exc:
            return json.dumps({"ok": False, "error": str(exc)}, indent=2)

    @mcp.tool()
    def ask_analyst(question: str, strategy: str = "schema_linked_repair") -> str:
        """Translate a natural-language analytics question to guarded T-SQL, execute it, and return results."""
        strat: StrategyName = (
            strategy
            if strategy in ("baseline_rule", "schema_linked_repair", "llm")
            else "schema_linked_repair"
        )
        ans = analyst_svc.ask(question, strategy=strat, max_rows=cfg.sql_max_rows)
        result: dict[str, Any] = {
            "question": ans.question,
            "strategy": ans.strategy,
            "generated_tsql": ans.generated_tsql,
            "safe_tsql": ans.safe_tsql,
            "blocked": ans.blocked,
            "block_reason": ans.block_reason,
            "repaired": ans.repaired,
            "row_count": len(ans.rows),
            "execution_ms": ans.execution_ms,
            "rows": ans.rows,
        }
        return json.dumps(result, indent=2, default=str)

    return mcp


if __name__ == "__main__":
    server = build_mcp_server()
    server.run(transport="streamable-http")
