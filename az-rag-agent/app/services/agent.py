from __future__ import annotations

import re
import time
from typing import Any, Literal

import httpx

from app.config import Settings
from app.schemas import (
    AgentAskResponse,
    RetrievalMode,
    RetrievedHit,
    ToolCallTrace,
)
from app.services.retrievers import BaseRetriever, tokenize

SQL_INTENT_KEYWORDS = {
    "how many", "count", "total", "average", "avg", "spend", "cost", "budget",
    "events", "rows", "ttft", "tpot", "slo", "duplicate", "top", "provider_family",
    "rate_limited", "error_bypass", "gateway_events", "model_pricing", "live metrics",
    "actual", "current", "observed",
}

RAG_INTENT_KEYWORDS = {
    "how", "why", "what does", "runbook", "recommend", "remediate", "remediation",
    "guardrail", "limit", "quota", "hnsw", "diskann", "rrf", "autopause", "rbac",
    "policy", "architecture", "difference", "compare", "parameter", "syntax",
    "exclude", "troubleshoot", "fix", "error code", "40613", "429", "422",
}


def _has_keyword(text: str, keywords: set[str]) -> bool:
    for kw in keywords:
        if " " in kw:
            if kw in text:
                return True
        elif re.search(rf"\b{re.escape(kw)}\b", text):
            return True
    return False


def classify_intent(question: str, enable_f2_sql: bool = True) -> Literal["rag_only", "sql_only", "hybrid_sql_and_rag"]:
    if not enable_f2_sql:
        return "rag_only"
    q = question.lower()
    wants_sql = _has_keyword(q, SQL_INTENT_KEYWORDS)
    wants_rag = _has_keyword(q, RAG_INTENT_KEYWORDS)
    if wants_sql and wants_rag:
        return "hybrid_sql_and_rag"
    if wants_sql and not wants_rag:
        return "sql_only"
    return "rag_only"


def compute_groundedness(answer: str, chunks: list[RetrievedHit], sql_result: dict[str, Any] | None) -> float:
    """Measures fraction of informative answer tokens grounded in retrieved chunks or SQL evidence."""
    evidence_parts = [f"{c.title} {c.content} {c.chunk_id}" for c in chunks]
    if sql_result and sql_result.get("rows"):
        evidence_parts.append(str(sql_result.get("rows")))
        evidence_parts.append(str(sql_result.get("safe_tsql", "")))
    evidence_tokens = set(tokenize(" ".join(evidence_parts)))
    if not evidence_tokens:
        return 0.0

    # Strip boilerplate citation framing tokens before scoring
    cleaned = re.sub(r"\[[^\]]+\]", " ", answer)
    ans_tokens = [t for t in tokenize(cleaned) if t not in {"evidence", "runbook", "summary", "live", "sql", "query", "rows", "f2", "f3", "metrics", "guidance"}]
    if not ans_tokens:
        return 1.0
    supported = sum(1 for t in ans_tokens if t in evidence_tokens)
    return round(min(1.0, supported / len(ans_tokens)), 4)


def compute_citation_precision(citations: list[str], chunks: list[RetrievedHit], has_sql: bool) -> float:
    if not citations:
        return 0.0
    valid_ids = {c.chunk_id for c in chunks}
    if has_sql:
        valid_ids.add("F2-SQL")
    valid = sum(1 for cid in citations if cid in valid_ids)
    return round(valid / len(citations), 4)


class F2SqlClient:
    """Calls F2 az-sql-analyst live REST/MCP endpoint (Always-Free Azure SQL or local SQLite)."""

    def __init__(self, base_url: str, timeout_s: float = 20.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s

    def ask(self, question: str, strategy: str = "schema_linked_repair") -> dict[str, Any]:
        with httpx.Client(timeout=self.timeout_s) as client:
            resp = client.post(
                f"{self.base_url}/v1/ask",
                json={"question": question, "strategy": strategy, "max_rows": 20},
            )
            resp.raise_for_status()
            return resp.json()


class MultiToolAgent:
    """Orchestrates F3 grounded RAG retrieval (Azure AI Search / Cosmos DiskANN) + live F2 SQL MCP calls."""

    def __init__(
        self,
        retriever: BaseRetriever,
        settings: Settings,
        f2_client: F2SqlClient | None = None,
    ) -> None:
        self.retriever = retriever
        self.settings = settings
        self.f2_client = f2_client or F2SqlClient(settings.f2_sql_analyst_url)

    def ask(
        self,
        question: str,
        *,
        mode: RetrievalMode = "hybrid_rrf",
        top_k: int = 4,
        enable_f2_sql: bool = True,
    ) -> AgentAskResponse:
        t_start = time.perf_counter()
        route = classify_intent(question, enable_f2_sql=enable_f2_sql)
        tool_calls: list[ToolCallTrace] = []
        retrieved_chunks: list[RetrievedHit] = []
        sql_result: dict[str, Any] | None = None

        # 1. Optional F2 Live SQL Tool Call
        if route in {"sql_only", "hybrid_sql_and_rag"}:
            t_sql = time.perf_counter()
            try:
                sql_result = self.f2_client.ask(question)
                sql_ms = round((time.perf_counter() - t_sql) * 1000.0, 2)
                tool_calls.append(
                    ToolCallTrace(
                        tool_name="f2_sql_ask_analyst",
                        backend="az-sql-analyst",
                        input_summary=question[:120],
                        latency_ms=sql_ms,
                        ok=not bool(sql_result.get("blocked")),
                        detail=f"rows={sql_result.get('row_count', 0)}, blocked={sql_result.get('blocked', False)}",
                    )
                )
            except Exception as exc:
                sql_ms = round((time.perf_counter() - t_sql) * 1000.0, 2)
                tool_calls.append(
                    ToolCallTrace(
                        tool_name="f2_sql_ask_analyst",
                        backend="az-sql-analyst",
                        input_summary=question[:120],
                        latency_ms=sql_ms,
                        ok=False,
                        detail=f"f2_unavailable:{exc}",
                    )
                )
                # Graceful fallback to RAG if F2 server is offline
                if route == "sql_only":
                    route = "rag_only"

        # 2. Grounded RAG Retrieval
        if route in {"rag_only", "hybrid_sql_and_rag"}:
            ret = self.retriever.retrieve(question, mode=mode, top_k=top_k)
            retrieved_chunks = ret.hits
            tool_calls.append(
                ToolCallTrace(
                    tool_name=f"f3_retrieve_{mode}",
                    backend=ret.backend,
                    input_summary=f"q='{question[:90]}', top_k={top_k}",
                    latency_ms=ret.latency_ms,
                    ok=len(ret.hits) > 0,
                    ru_charge=ret.ru_charge,
                    detail=f"hits={len(ret.hits)}",
                )
            )

        # 3. Synthesize strictly grounded, citation-backed answer
        sections: list[str] = []
        citations: list[str] = []

        if sql_result and not sql_result.get("blocked") and sql_result.get("rows"):
            preview_rows = sql_result["rows"][:4]
            row_strs = [", ".join(f"{k}={v}" for k, v in row.items()) for row in preview_rows]
            sections.append(
                f"Live SQL metrics [F2-SQL] ({sql_result.get('row_count', len(preview_rows))} rows): "
                + " | ".join(row_strs)
            )
            citations.append("F2-SQL")

        if retrieved_chunks:
            top_evidence = retrieved_chunks[: min(3, len(retrieved_chunks))]
            rag_bullets = []
            for hit in top_evidence:
                # Extract the two most informative sentences directly from verified chunk content
                sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", hit.content) if s.strip()]
                snippet = " ".join(sentences[:2])
                rag_bullets.append(f"[{hit.chunk_id}] {hit.title}: {snippet}")
                citations.append(hit.chunk_id)
            sections.append("Runbook guidance:\n" + "\n".join(rag_bullets))

        answer = "\n\n".join(sections) if sections else "No grounded evidence found for this query."
        groundedness = compute_groundedness(answer, retrieved_chunks, sql_result)
        total_ms = round((time.perf_counter() - t_start) * 1000.0, 2)

        return AgentAskResponse(
            question=question,
            route=route,
            answer=answer,
            citations=citations,
            retrieved_chunks=retrieved_chunks,
            sql_result=sql_result,
            tool_calls=tool_calls,
            groundedness_score=groundedness,
            total_latency_ms=total_ms,
        )
