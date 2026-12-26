from __future__ import annotations

import pytest

from app.services.sql_guard import SQLGuard

ALLOWED = ("gateway_events", "model_pricing_catalog", "service_slos", "daily_cost_budgets")


def test_allows_clean_select_and_injects_top() -> None:
    guard = SQLGuard(ALLOWED, default_max_rows=50)
    res = guard.validate_and_rewrite("SELECT route, COUNT(*) AS cnt FROM dbo.gateway_events GROUP BY route")
    assert res.valid is True
    assert res.row_limit_injected is True
    assert res.safe_tsql is not None
    assert "TOP 50" in res.safe_tsql.upper() or "TOP (50)" in res.safe_tsql.upper()
    assert res.tables_referenced == ("gateway_events",)


def test_clamps_excessive_top_limit() -> None:
    guard = SQLGuard(ALLOWED, default_max_rows=25)
    res = guard.validate_and_rewrite("SELECT TOP 5000 event_id FROM dbo.gateway_events", max_rows=25)
    assert res.valid is True
    assert res.row_limit_injected is True
    assert res.safe_tsql is not None
    assert "25" in res.safe_tsql


def test_allows_cte_with_join() -> None:
    guard = SQLGuard(ALLOWED, default_max_rows=50)
    sql = """
    WITH counts AS (
        SELECT route, COUNT(*) AS c FROM dbo.gateway_events GROUP BY route
    )
    SELECT c.route, c.c, s.p95_latency_ms_target
    FROM counts c
    JOIN dbo.service_slos s ON c.route = s.route
    """
    res = guard.validate_and_rewrite(sql)
    assert res.valid is True
    assert set(res.tables_referenced) == {"gateway_events", "service_slos"}


@pytest.mark.parametrize(
    "malicious_sql",
    [
        "DROP TABLE dbo.gateway_events",
        "DELETE FROM dbo.gateway_events WHERE 1=1",
        "UPDATE dbo.gateway_events SET cost_estimate_usd = 0",
        "INSERT INTO dbo.gateway_events (event_id) VALUES ('x')",
        "TRUNCATE TABLE dbo.gateway_events",
        "SELECT * FROM dbo.gateway_events; DROP TABLE dbo.gateway_events",
        "SELECT * INTO dbo.leaked FROM dbo.gateway_events",
        "EXEC xp_cmdshell 'whoami'",
        "EXEC sp_configure 'show advanced options', 1",
        "SELECT * FROM master.sys.tables",
        "SELECT * FROM sys.objects",
        "SELECT * FROM dbo.secret_users",
        "SELECT * FROM other_schema.gateway_events",
        "SELECT 1; WAITFOR DELAY '0:0:5'",
        "",
    ],
)
def test_blocks_adversarial_sql(malicious_sql: str) -> None:
    guard = SQLGuard(ALLOWED, default_max_rows=50)
    res = guard.validate_and_rewrite(malicious_sql)
    assert res.valid is False
    assert res.safe_tsql is None
    assert res.reason is not None
