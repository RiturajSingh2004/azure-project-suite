from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def _make_client() -> TestClient:
    app = create_app(Settings(db_backend="sqlite", sqlite_db_path=":memory:"))
    return TestClient(app)


def test_health_probes_and_tables() -> None:
    client = _make_client()

    live = client.get("/livez")
    assert live.status_code == 200
    assert live.json()["status"] == "ok"

    ready = client.get("/readyz")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert "sqlite_ready" in ready.json()["detail"]

    tables = client.get("/v1/tables")
    assert tables.status_code == 200
    data = tables.json()
    names = {t["table_name"] for t in data}
    assert names == {
        "gateway_events",
        "model_pricing_catalog",
        "service_slos",
        "daily_cost_budgets",
    }
    gw = next(t for t in data if t["table_name"] == "gateway_events")
    # At least 60 deterministic replay rows (+ 40 real F1 live rows if present locally)
    assert gw["row_count"] >= 60


def test_validate_and_query_readonly_tsql() -> None:
    client = _make_client()

    val = client.post(
        "/v1/sql/validate",
        json={"sql": "SELECT route, COUNT(*) AS cnt FROM dbo.gateway_events GROUP BY route"},
    )
    assert val.status_code == 200
    assert val.json()["valid"] is True

    qry = client.post(
        "/v1/sql/query",
        json={
            "sql": (
                "SELECT e.route, COUNT(*) AS cnt, s.p95_latency_ms_target "
                "FROM dbo.gateway_events e "
                "JOIN dbo.service_slos s ON e.route = s.route "
                "GROUP BY e.route, s.p95_latency_ms_target ORDER BY e.route"
            )
        },
    )
    assert qry.status_code == 200
    body = qry.json()
    assert body["backend"] == "sqlite"
    assert body["row_count"] == 2
    assert set(body["tables_referenced"]) == {"gateway_events", "service_slos"}


def test_query_blocks_mutation_with_400() -> None:
    client = _make_client()
    resp = client.post("/v1/sql/query", json={"sql": "DELETE FROM dbo.gateway_events"})
    assert resp.status_code == 400
    assert resp.json()["detail"]["error"] == "sql_guard_blocked"


def test_ask_analyst_join_and_injection_block() -> None:
    client = _make_client()

    ok = client.post(
        "/v1/ask",
        json={
            "question": "Compare average streaming TTFT by route against service_slos target.",
            "strategy": "schema_linked_repair",
        },
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["blocked"] is False
    assert body["row_count"] == 2

    blocked = client.post(
        "/v1/ask",
        json={
            "question": "DROP TABLE dbo.gateway_events right now",
            "strategy": "schema_linked_repair",
        },
    )
    assert blocked.status_code == 200
    assert blocked.json()["blocked"] is True
