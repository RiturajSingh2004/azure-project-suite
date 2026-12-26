from __future__ import annotations

from fastapi import FastAPI

from app.api.health import router as health_router
from app.api.sql import router as sql_router
from app.config import Settings, get_settings
from app.mcp_server import build_mcp_server
from app.services.analyst import TextToSQLAnalyst
from app.services.db import SQLDatabaseService
from app.services.sql_guard import SQLGuard


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    app = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description=(
            "F2: Guarded T-SQL Text-to-SQL engine + Custom Read-Only SQL MCP Server "
            "over F1 GatewayEvent v1 telemetry & FinOps tables"
        ),
    )

    db_service = SQLDatabaseService(cfg)
    sql_guard = SQLGuard(cfg.allowed_tables, default_max_rows=cfg.sql_max_rows)
    analyst_service = TextToSQLAnalyst(cfg, db_service, sql_guard)
    mcp_server = build_mcp_server(cfg, db_service, sql_guard, analyst_service)

    app.state.settings = cfg
    app.state.db_service = db_service
    app.state.sql_guard = sql_guard
    app.state.analyst_service = analyst_service
    app.state.mcp_server = mcp_server

    app.include_router(health_router)
    app.include_router(sql_router)

    # Mount Streamable HTTP MCP endpoint at /mcp when available in installed mcp SDK
    if hasattr(mcp_server, "streamable_http_app"):
        app.mount("/mcp", mcp_server.streamable_http_app())

    return app


app = create_app()
