from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(tags=["health"])


@router.get("/livez")
def livez(request: Request) -> dict[str, str]:
    settings = request.app.state.settings
    return {"status": "alive", "service": settings.service_name, "version": settings.service_version}


@router.get("/readyz")
def readyz(request: Request) -> dict[str, str]:
    retriever = request.app.state.retriever
    ok, detail = retriever.health_check()
    return {"status": "ready" if ok else "degraded", "backend": retriever.backend_name, "detail": detail}
