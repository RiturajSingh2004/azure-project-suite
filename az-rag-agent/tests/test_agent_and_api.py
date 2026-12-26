from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.agent import F2SqlClient, classify_intent
from app.services.embeddings import HashEmbedder
from app.services.retrievers import LocalDualRetriever


class StubF2SqlClient(F2SqlClient):
    def __init__(self) -> None:
        super().__init__(base_url="http://stub")

    def ask(self, question: str, strategy: str = "schema_linked_repair") -> dict:
        return {
            "question": question,
            "strategy": strategy,
            "safe_tsql": "SELECT TOP 100 route, AVG(ttft_ms) AS avg_ttft_ms FROM dbo.gateway_events GROUP BY route",
            "blocked": False,
            "row_count": 2,
            "rows": [
                {"route": "fast", "avg_ttft_ms": 168.33, "slo_status": "within_slo"},
                {"route": "strong", "avg_ttft_ms": 171.5, "slo_status": "within_slo"},
            ],
        }


def _client() -> TestClient:
    cfg = Settings(rag_backend="local", embedder_kind="hash")
    app = create_app(
        settings=cfg,
        retriever=LocalDualRetriever(HashEmbedder()),
        f2_client=StubF2SqlClient(),
    )
    return TestClient(app)


def test_health_and_corpus_stats() -> None:
    client = _client()
    r1 = client.get("/livez")
    assert r1.status_code == 200
    assert r1.json()["status"] == "alive"

    r2 = client.get("/readyz")
    assert r2.status_code == 200
    assert r2.json()["status"] == "ready"

    r3 = client.get("/v1/corpus/stats")
    assert r3.status_code == 200
    assert r3.json()["total_chunks"] == 48


def test_retrieve_endpoint() -> None:
    client = _client()
    resp = client.post(
        "/v1/retrieve",
        json={"query": "Cosmos DB ORDER BY RANK RRF VectorDistance FullTextScore", "mode": "hybrid_rrf", "top_k": 3},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["hits"]) == 3
    assert any(h["chunk_id"] == "cos-04" for h in body["hits"])


def test_intent_classification_and_hybrid_multitool_agent() -> None:
    assert classify_intent("What are the HNSW efConstruction defaults in Azure AI Search?") == "rag_only"
    assert classify_intent("Show total spend and count by provider_family") == "sql_only"
    assert (
        classify_intent("Check actual average TTFT vs SLO for fast route and explain the SRE runbook remediation")
        == "hybrid_sql_and_rag"
    )

    client = _client()
    resp = client.post(
        "/v1/agent/ask",
        json={
            "question": "Check actual average TTFT vs SLO for fast route and explain the SRE runbook remediation",
            "mode": "hybrid_rrf",
            "top_k": 4,
            "enable_f2_sql": True,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["route"] == "hybrid_sql_and_rag"
    assert "F2-SQL" in body["citations"]
    assert len(body["retrieved_chunks"]) == 4
    assert len(body["tool_calls"]) == 2
    assert body["groundedness_score"] >= 0.85
    assert "168.33" in body["answer"]
