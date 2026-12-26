from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_livez_and_readyz() -> None:
    app = create_app(Settings(llm_provider="mock", safety_mode="off"))
    client = TestClient(app)

    live = client.get("/livez")
    assert live.status_code == 200
    assert live.json() == {"status": "ok"}

    ready = client.get("/readyz")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
