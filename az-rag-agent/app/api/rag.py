from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, HTTPException, Request

from app.schemas import AgentAskRequest, AgentAskResponse, RetrieveRequest, RetrieveResponse
from app.services.agent import MultiToolAgent
from app.services.corpus import get_corpus_chunks
from app.services.retrievers import BaseRetriever, build_retriever

router = APIRouter(prefix="/v1", tags=["rag-agent"])


def _get_retriever(request: Request, requested_backend: str | None) -> BaseRetriever:
    default_retriever: BaseRetriever = request.app.state.retriever
    if requested_backend is None or requested_backend == default_retriever.backend_name:
        return default_retriever
    cache: dict[str, BaseRetriever] = request.app.state.retriever_cache
    if requested_backend not in cache:
        try:
            cache[requested_backend] = build_retriever(request.app.state.settings, backend=requested_backend)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Backend '{requested_backend}' unavailable: {exc}") from exc
    return cache[requested_backend]


@router.get("/corpus/stats")
def corpus_stats() -> dict:
    chunks = get_corpus_chunks()
    by_cat = Counter(c.category for c in chunks)
    return {
        "total_chunks": len(chunks),
        "categories": dict(sorted(by_cat.items())),
    }


@router.post("/retrieve", response_model=RetrieveResponse)
def retrieve(req: RetrieveRequest, request: Request) -> RetrieveResponse:
    retriever = _get_retriever(request, req.backend)
    return retriever.retrieve(
        req.query,
        mode=req.mode,
        top_k=req.top_k,
        category_filter=req.category_filter,
    )


@router.post("/agent/ask", response_model=AgentAskResponse)
def agent_ask(req: AgentAskRequest, request: Request) -> AgentAskResponse:
    retriever = _get_retriever(request, req.backend)
    agent = MultiToolAgent(
        retriever=retriever,
        settings=request.app.state.settings,
        f2_client=request.app.state.f2_client,
    )
    return agent.ask(
        req.question,
        mode=req.mode,
        top_k=req.top_k,
        enable_f2_sql=req.enable_f2_sql,
    )
