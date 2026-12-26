from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ColumnInfo(BaseModel):
    name: str
    data_type: str
    nullable: bool = True
    description: str = ""


class TableInfo(BaseModel):
    schema_name: str = "dbo"
    table_name: str
    row_count: int
    description: str
    columns: list[ColumnInfo]


class SqlValidateRequest(BaseModel):
    sql: str = Field(..., min_length=1, max_length=8000)
    max_rows: int = Field(default=100, ge=1, le=1000)


class SqlValidateResponse(BaseModel):
    valid: bool
    safe_tsql: str | None = None
    tables_referenced: list[str] = Field(default_factory=list)
    row_limit_injected: bool = False
    reason: str | None = None


class SqlQueryRequest(BaseModel):
    sql: str = Field(..., min_length=1, max_length=8000)
    max_rows: int = Field(default=100, ge=1, le=1000)


class SqlQueryResponse(BaseModel):
    safe_tsql: str
    backend: Literal["sqlite", "azure_sql"]
    columns: list[str]
    rows: list[dict[str, Any]]
    row_count: int
    execution_ms: float
    tables_referenced: list[str]


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    strategy: Literal["baseline_rule", "schema_linked_repair", "llm"] | None = None
    max_rows: int = Field(default=100, ge=1, le=1000)


class AskResponse(BaseModel):
    question: str
    strategy: str
    generated_tsql: str
    safe_tsql: str | None
    blocked: bool = False
    block_reason: str | None = None
    repaired: bool = False
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    row_count: int = 0
    execution_ms: float = 0.0
