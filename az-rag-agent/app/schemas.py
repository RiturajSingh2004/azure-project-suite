from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

RetrievalBackend = Literal["local", "azure_search", "cosmos_diskann"]
RetrievalMode = Literal["vector", "bm25", "hybrid_rrf"]


class CorpusChunk(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    category: str
    source_doc: str
    tags: list[str] = Field(default_factory=list)
    content: str


class RetrievedHit(BaseModel):
    chunk_id: str
    title: str
    category: str
    source_doc: str
    content: str
    score: float
    rank: int


class RetrieveRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    backend: RetrievalBackend | None = None
    mode: RetrievalMode = "hybrid_rrf"
    top_k: int = Field(default=5, ge=1, le=20)
    category_filter: str | None = None


class RetrieveResponse(BaseModel):
    query: str
    backend: str
    mode: str
    latency_ms: float
    ru_charge: float | None = None
    hits: list[RetrievedHit]


class ToolCallTrace(BaseModel):
    tool_name: str
    backend: str
    input_summary: str
    latency_ms: float
    ok: bool
    ru_charge: float | None = None
    detail: str | None = None


class AgentAskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1200)
    backend: RetrievalBackend | None = None
    mode: RetrievalMode = "hybrid_rrf"
    top_k: int = Field(default=4, ge=1, le=10)
    enable_f2_sql: bool = True


class AgentAskResponse(BaseModel):
    question: str
    route: Literal["rag_only", "sql_only", "hybrid_sql_and_rag"]
    answer: str
    citations: list[str]
    retrieved_chunks: list[RetrievedHit]
    sql_result: dict[str, Any] | None = None
    tool_calls: list[ToolCallTrace]
    groundedness_score: float
    total_latency_ms: float
