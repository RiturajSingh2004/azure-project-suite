from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas import GatewayEvent, estimate_cost_usd, hash_prompt


def test_gateway_event_schema_and_cost() -> None:
    h = hash_prompt("hello")
    assert len(h) == 64

    cost = estimate_cost_usd("openai/gpt-4o-mini", input_tokens=1_000_000, output_tokens=1_000_000)
    assert cost == pytest.approx(0.75)

    evt = GatewayEvent(
        request_id="req_1234",
        route="fast",
        provider="github_models",
        model="openai/gpt-4o-mini",
        prompt_chars=5,
        prompt_sha256=h,
        input_tokens=10,
        output_tokens=20,
        latency_ms=120,
        cost_estimate_usd=estimate_cost_usd("openai/gpt-4o-mini", 10, 20),
        safety_verdict="allow",
        outcome="ok",
        http_status=200,
    )
    assert evt.schema_version == "1.0"

    with pytest.raises(ValidationError):
        GatewayEvent.model_validate({**evt.model_dump(), "unexpected_field": 1})
