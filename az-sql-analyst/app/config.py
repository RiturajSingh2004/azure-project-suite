from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-driven settings for F2 az-sql-analyst."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "az-sql-analyst"
    app_version: str = "0.1.0"

    # Database backend
    db_backend: Literal["sqlite", "azure_sql"] = "sqlite"
    sqlite_db_path: str = "../data/local/f2_analyst.db"
    f1_events_jsonl_path: str = "../data/local/f1_azure_events_live.jsonl"

    # Always-Free Azure SQL Serverless (least-privilege db_datareader user)
    azure_sql_server: str | None = None
    azure_sql_database: str = "sqldb-azsuite-analyst"
    azure_sql_user: str | None = None
    azure_sql_password: str | None = None
    azure_sql_driver: str = "ODBC Driver 18 for SQL Server"
    azure_sql_resume_retries: int = Field(default=5, ge=1, le=10)

    # SQL guardrails
    sql_max_rows: int = Field(default=100, ge=1, le=1000)
    sql_timeout_seconds: int = Field(default=15, ge=1, le=60)
    allowed_tables: tuple[str, ...] = (
        "gateway_events",
        "model_pricing_catalog",
        "service_slos",
        "daily_cost_budgets",
    )

    # Text-to-SQL strategy
    analyst_strategy: Literal["baseline_rule", "schema_linked_repair", "llm"] = (
        "schema_linked_repair"
    )
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"

    port: int = 8081


@lru_cache
def get_settings() -> Settings:
    return Settings()
