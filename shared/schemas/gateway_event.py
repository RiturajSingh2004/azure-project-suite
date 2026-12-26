"""Canonical GatewayEvent v1 schema shared across the entire Azure Project Suite.

Consumed by:
- F1 (az-llm-gateway): emits events to stdout/App Insights & local JSONL
- F2 (az-sql-analyst): loads events into Azure SQL for guarded Text-to-SQL
- F4 (streamlab): replays events through Kafka/Redpanda -> Flink -> PySpark
- F5 (lakehouse-router-ds): Bronze/Silver/Gold + calibrated routing classifier
- P1/P2 (cloud lakehouse & GPU router): Event Hubs -> Databricks & live router
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "1.0"

# Indicative USD per 1M tokens (input, output) for cost estimation & Pareto modeling.
MODEL_PRICING_USD_PER_1M: dict[str, tuple[float, float]] = {
    "openai/gpt-4o-mini": (0.15, 0.60),
    "gpt-4o-mini": (0.15, 0.60),
    "openai/gpt-4o": (2.50, 10.00),
    "gpt-4o": (2.50, 10.00),
    "openai/gpt-4.1-mini": (0.40, 1.60),
    "openai/gpt-4.1": (2.00, 8.00),
    "microsoft/phi-4": (0.12, 0.48),
    "meta/llama-3.3-70b-instruct": (0.60, 0.80),
    "mock-fast": (0.10, 0.30),
    "mock-strong": (2.50, 10.00),
}


def hash_prompt(prompt: str) -> str:
    """Return SHA-256 hex digest of a prompt so raw text stays out of logs."""
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    """Estimate request cost in USD from token usage."""
    key = model.lower()
    in_rate, out_rate = MODEL_PRICING_USD_PER_1M.get(key, (0.50, 1.50))
    cost = (input_tokens * in_rate + output_tokens * out_rate) / 1_000_000.0
    return round(cost, 8)


class GatewayEvent(BaseModel):
    """Canonical structured telemetry event emitted per LLM gateway request."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    event_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    timestamp_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    request_id: str
    route: Literal["fast", "strong"]
    provider: Literal["github_models", "foundry", "mock"]
    model: str
    fallback_used: bool = False
    stream: bool = False
    prompt_chars: int = Field(ge=0)
    prompt_sha256: str = Field(min_length=64, max_length=64)
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    latency_ms: int = Field(ge=0)
    ttft_ms: int | None = Field(default=None, ge=0)
    tpot_ms: float | None = Field(default=None, ge=0.0)
    cost_estimate_usd: float = Field(default=0.0, ge=0.0)
    safety_verdict: Literal["allow", "block", "skipped", "error_bypass"] = "skipped"
    outcome: Literal["ok", "blocked", "rate_limited", "timeout", "upstream_error"]
    http_status: int = Field(ge=100, le=599)
    error_code: str | None = None
    dataset_tag: str | None = Field(default=None, max_length=64)
