from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status

from app.schemas import (
    AskRequest,
    AskResponse,
    SqlQueryRequest,
    SqlQueryResponse,
    SqlValidateRequest,
    SqlValidateResponse,
    TableInfo,
)
from app.services.db import DatabaseExecutionError

router = APIRouter(prefix="/v1", tags=["sql-analyst"])


@router.get("/tables", response_model=list[TableInfo])
async def list_tables(request: Request) -> list[TableInfo]:
    return request.app.state.db_service.list_tables()


@router.post("/sql/validate", response_model=SqlValidateResponse)
async def validate_sql(body: SqlValidateRequest, request: Request) -> SqlValidateResponse:
    res = request.app.state.sql_guard.validate_and_rewrite(body.sql, max_rows=body.max_rows)
    return SqlValidateResponse(
        valid=res.valid,
        safe_tsql=res.safe_tsql,
        tables_referenced=list(res.tables_referenced),
        row_limit_injected=res.row_limit_injected,
        reason=res.reason,
    )


@router.post("/sql/query", response_model=SqlQueryResponse)
async def query_sql(body: SqlQueryRequest, request: Request) -> SqlQueryResponse:
    guard = request.app.state.sql_guard
    db = request.app.state.db_service
    res = guard.validate_and_rewrite(body.sql, max_rows=body.max_rows)
    if not res.valid or not res.safe_tsql:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "sql_guard_blocked", "reason": res.reason},
        )
    try:
        cols, rows, elapsed = db.execute_readonly(res.safe_tsql)
    except DatabaseExecutionError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "sql_execution_failed", "reason": str(exc)},
        ) from exc

    return SqlQueryResponse(
        safe_tsql=res.safe_tsql,
        backend=db.backend,
        columns=cols,
        rows=rows,
        row_count=len(rows),
        execution_ms=elapsed,
        tables_referenced=list(res.tables_referenced),
    )


@router.post("/ask", response_model=AskResponse)
async def ask_analyst(body: AskRequest, request: Request) -> AskResponse:
    analyst = request.app.state.analyst_service
    ans = analyst.ask(body.question, strategy=body.strategy, max_rows=body.max_rows)
    return AskResponse(
        question=ans.question,
        strategy=ans.strategy,
        generated_tsql=ans.generated_tsql,
        safe_tsql=ans.safe_tsql,
        blocked=ans.blocked,
        block_reason=ans.block_reason,
        repaired=ans.repaired,
        columns=ans.columns,
        rows=ans.rows,
        row_count=len(ans.rows),
        execution_ms=ans.execution_ms,
    )
