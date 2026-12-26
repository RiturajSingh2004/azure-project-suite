from __future__ import annotations

from fastapi import FastAPI

from app.api.health import router as health_router
from app.api.rag import router as rag_router
from app.config import Settings, get_settings
from app.services.agent import F2SqlClient
from app.services.retrievers import BaseRetriever, build_retriever


def create_app(
    settings: Settings | None = None,
    retriever: BaseRetriever | None = None,
    f2_client: F2SqlClient | None = None,
) -> FastAPI:
    cfg = settings or get_settings()
    app = FastAPI(title="F3 az-rag-agent", version=cfg.service_version)
    default_ret = retriever or build_retriever(cfg)
    app.state.settings = cfg
    app.state.retriever = default_ret
    app.state.retriever_cache = {default_ret.backend_name: default_ret}
    app.state.f2_client = f2_client or F2SqlClient(cfg.f2_sql_analyst_url)

    app.include_router(health_router)
    app.include_router(rag_router)
    return app


app = create_app()
