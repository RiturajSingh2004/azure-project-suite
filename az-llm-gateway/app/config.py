from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-driven settings for az-llm-gateway."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "az-llm-gateway"
    app_version: str = "0.1.0"

    # Provider switch
    llm_provider: Literal["mock", "github_models", "foundry"] = "mock"
    github_models_token: str | None = None
    github_models_base_url: str = "https://models.github.ai/inference"
    foundry_endpoint: str | None = None
    foundry_api_key: str | None = None

    # Routes
    fast_model: str = "openai/gpt-4o-mini"
    strong_model: str = "openai/gpt-4o"
    enable_fallback: bool = True

    # Auth (empty = local dev mode, bypasses X-API-Key)
    gateway_api_key: str | None = None

    # Caps & reliability
    max_prompt_chars: int = Field(default=4000, ge=1, le=32000)
    max_output_tokens_cap: int = Field(default=512, ge=1, le=4096)
    upstream_timeout_seconds: float = Field(default=30.0, gt=0.0)
    rate_limit_rps: float = Field(default=5.0, gt=0.0)
    rate_limit_burst: int = Field(default=10, ge=1)

    # Safety
    safety_mode: Literal["off", "heuristic", "azure_content_safety"] = "heuristic"
    content_safety_endpoint: str | None = None
    content_safety_api_key: str | None = None
    content_safety_max_severity: int = Field(default=4, ge=0, le=7)
    safety_fail_closed: bool = False

    # Observability & event sinks
    log_level: str = "INFO"
    applicationinsights_connection_string: str | None = None
    event_jsonl_path: str | None = None
    port: int = 8080

    def model_for_route(self, route: Literal["fast", "strong"]) -> str:
        if self.llm_provider == "mock":
            return "mock-fast" if route == "fast" else "mock-strong"
        return self.fast_model if route == "fast" else self.strong_model

    def fallback_route(self, route: Literal["fast", "strong"]) -> Literal["fast", "strong"]:
        return "strong" if route == "fast" else "fast"


@lru_cache
def get_settings() -> Settings:
    return Settings()
