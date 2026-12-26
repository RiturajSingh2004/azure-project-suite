from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    service_name: str = "az-rag-agent"
    service_version: str = "0.1.0"

    rag_backend: Literal["local", "azure_search", "cosmos_diskann"] = "local"
    embedder_kind: Literal["bge_small", "hash"] = "hash"
    embedding_dim: int = 384
    fastembed_cache_dir: str = "D:/azure-project-suite/.cache/fastembed"

    # Azure AI Search Free (F0)
    azure_search_endpoint: str | None = None
    azure_search_index: str = "azsuite-rag-hnsw"
    azure_search_api_key: str | None = None

    # Azure Cosmos DB for NoSQL Free (DiskANN + BM25 RRF)
    azure_cosmos_endpoint: str | None = None
    azure_cosmos_key: str | None = None
    azure_cosmos_database: str = "ragdb"
    azure_cosmos_container: str = "chunks"

    # Azure Blob Storage
    azure_storage_account_url: str | None = None
    azure_storage_container: str = "rag-corpus"
    azure_storage_connection_string: str | None = None

    # F2 az-sql-analyst integration
    f2_sql_analyst_url: str = "http://127.0.0.1:8081"
    f2_mcp_url: str = "http://127.0.0.1:8081/mcp"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
