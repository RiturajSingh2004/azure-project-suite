from __future__ import annotations

from fastapi import FastAPI

from app.api import chat, health
from app.config import Settings, get_settings
from app.core.logging import configure_logging_and_otel
from app.services.llm import LLMGatewayService
from app.services.ratelimit import TokenBucketRateLimiter
from app.services.safety import ContentSafetyService
from app.services.telemetry import EventEmitter


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    configure_logging_and_otel(cfg)

    app = FastAPI(title=cfg.app_name, version=cfg.app_version)
    app.dependency_overrides[get_settings] = lambda: cfg

    app.state.settings = cfg
    app.state.llm_service = LLMGatewayService(cfg)
    app.state.safety_service = ContentSafetyService(cfg)
    app.state.rate_limiter = TokenBucketRateLimiter(
        rate_per_second=cfg.rate_limit_rps,
        burst=cfg.rate_limit_burst,
    )
    app.state.event_emitter = EventEmitter(cfg.event_jsonl_path)

    app.include_router(health.router)
    app.include_router(chat.router)
    return app


app = create_app()
