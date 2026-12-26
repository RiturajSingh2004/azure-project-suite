from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.schemas import GatewayEvent
from app.services.llm import LLMUpstreamError


def test_chat_success_and_jsonl_emission(tmp_path: Path) -> None:
    jsonl_file = tmp_path / "events.jsonl"
    app = create_app(
        Settings(
            llm_provider="mock",
            safety_mode="heuristic",
            gateway_api_key="test-key",
            event_jsonl_path=str(jsonl_file),
        )
    )
    client = TestClient(app)

    unauth = client.post("/v1/chat", json={"prompt": "Hello Azure"})
    assert unauth.status_code == 401

    resp = client.post(
        "/v1/chat",
        headers={"X-API-Key": "test-key"},
        json={
            "prompt": "Explain Azure Container Apps scale to zero",
            "route": "fast",
            "dataset_tag": "unit",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["route"] == "fast"
    assert body["provider"] == "mock"
    assert body["model"] == "mock-fast"
    assert body["fallback_used"] is False
    assert body["safety_verdict"] == "allow"
    assert body["usage"]["input_tokens"] > 0
    assert body["usage"]["output_tokens"] > 0

    lines = jsonl_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    evt = GatewayEvent.model_validate_json(lines[0])
    assert evt.schema_version == "1.0"
    assert evt.outcome == "ok"
    assert evt.dataset_tag == "unit"
    assert evt.stream is False


def test_chat_stream_emits_ttft_and_tpot(tmp_path: Path) -> None:
    jsonl_file = tmp_path / "stream_events.jsonl"
    app = create_app(
        Settings(
            llm_provider="mock",
            safety_mode="off",
            event_jsonl_path=str(jsonl_file),
        )
    )
    client = TestClient(app)

    with client.stream(
        "POST",
        "/v1/chat/stream",
        json={"prompt": "Stream a short Azure overview", "route": "strong"},
    ) as resp:
        assert resp.status_code == 200
        raw = "".join(resp.iter_text())

    assert "event: delta" in raw
    assert "event: done" in raw

    lines = jsonl_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    evt = GatewayEvent.model_validate_json(lines[0])
    assert evt.stream is True
    assert evt.route == "strong"
    assert evt.ttft_ms is not None and evt.ttft_ms >= 0
    assert evt.tpot_ms is not None and evt.tpot_ms >= 0.0


def test_fallback_route_on_primary_failure(tmp_path: Path) -> None:
    jsonl_file = tmp_path / "fallback.jsonl"
    app = create_app(
        Settings(
            llm_provider="mock",
            safety_mode="off",
            enable_fallback=True,
            event_jsonl_path=str(jsonl_file),
        )
    )
    orig_call = app.state.llm_service._call_single

    async def flaky_call(**kwargs):
        if kwargs["route"] == "fast":
            raise LLMUpstreamError("simulated primary failure")
        return await orig_call(**kwargs)

    app.state.llm_service._call_single = flaky_call
    client = TestClient(app)

    resp = client.post("/v1/chat", json={"prompt": "Trigger fallback", "route": "fast"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["fallback_used"] is True
    assert body["route"] == "strong"
    assert body["model"] == "mock-strong"

    evt = GatewayEvent.model_validate_json(jsonl_file.read_text(encoding="utf-8").strip())
    assert evt.fallback_used is True
    assert evt.route == "strong"


def test_rate_limiter_returns_429() -> None:
    app = create_app(
        Settings(
            llm_provider="mock",
            safety_mode="off",
            rate_limit_rps=0.01,
            rate_limit_burst=1,
        )
    )
    client = TestClient(app)

    first = client.post("/v1/chat", json={"prompt": "req 1"})
    second = client.post("/v1/chat", json={"prompt": "req 2"})
    assert first.status_code == 200
    assert second.status_code == 429


def test_prompt_length_guard() -> None:
    app = create_app(Settings(llm_provider="mock", safety_mode="off", max_prompt_chars=20))
    client = TestClient(app)
    resp = client.post("/v1/chat", json={"prompt": "x" * 25})
    assert resp.status_code == 422


def test_list_routes() -> None:
    app = create_app(Settings(llm_provider="mock", safety_mode="off"))
    client = TestClient(app)
    resp = client.get("/v1/routes")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert {item["route"] for item in data} == {"fast", "strong"}
    assert json.dumps(data)


def test_malformed_upstream_payload_returns_502() -> None:
    app = create_app(
        Settings(
            llm_provider="foundry",
            foundry_endpoint="https://example.invalid/v1",
            foundry_api_key="dummy",
            safety_mode="off",
            enable_fallback=False,
        )
    )

    class _FakeCompletions:
        async def create(self, **kwargs):
            return "OK"

    class _FakeChat:
        completions = _FakeCompletions()

    class _FakeClient:
        chat = _FakeChat()

    app.state.llm_service._client = _FakeClient()
    client = TestClient(app)
    resp = client.post("/v1/chat", json={"prompt": "test"})
    assert resp.status_code == 502
