from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

# Ensure repository root (containing `shared/`) is importable in local dev & pytest.
_SUITE_ROOT = Path(__file__).resolve().parents[2]
if str(_SUITE_ROOT) not in sys.path:
    sys.path.insert(0, str(_SUITE_ROOT))

from shared.schemas.gateway_event import (  # noqa: E402
    GatewayEvent,
    estimate_cost_usd,
    hash_prompt,
)


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=32000)
    system_prompt: str | None = Field(default=None, max_length=2000)
    route: Literal["fast", "strong"] = "fast"
    max_output_tokens: int = Field(default=256, ge=1, le=4096)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    dataset_tag: str | None = Field(default=None, max_length=64)


class TokenUsage(BaseModel):
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)


class ChatResponse(BaseModel):
    request_id: str
    text: str
    route: Literal["fast", "strong"]
    provider: Literal["github_models", "foundry", "mock"]
    model: str
    fallback_used: bool
    usage: TokenUsage
    latency_ms: int = Field(ge=0)
    cost_estimate_usd: float = Field(ge=0.0)
    safety_verdict: Literal["allow", "block", "skipped", "error_bypass"]


class RouteInfo(BaseModel):
    route: Literal["fast", "strong"]
    provider: str
    model: str


__all__ = [
    "ChatRequest",
    "ChatResponse",
    "GatewayEvent",
    "RouteInfo",
    "TokenUsage",
    "estimate_cost_usd",
    "hash_prompt",
]
