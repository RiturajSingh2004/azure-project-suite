"""
End-to-end F3 ingestion pipeline:
  1. Loads secrets safely from Key Vault kv-azsuite-rs04 (via az cli, never echoed)
  2. Exports 48 technical runbook chunks to JSONL and uploads to Azure Blob Storage (rag-corpus)
  3. Embeds all 48 chunks once with real neural BAAI/bge-small-en-v1.5 (384-dim ONNX on D:\\)
  4. Indexes into BOTH:
       - Azure AI Search Free (azsuite-rag-hnsw, HNSW cosine + English Lucene BM25)
       - Azure Cosmos DB NoSQL Free (ragdb/chunks, 400 RU/s, DiskANN + Full-Text BM25)
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from azure.storage.blob import BlobServiceClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.services.corpus import export_corpus_jsonl, get_corpus_chunks  # noqa: E402
from app.services.embeddings import get_embedder  # noqa: E402
from app.services.retrievers import AzureSearchRetriever, CosmosDiskANNRetriever  # noqa: E402


def _kv_secret(vault: str, name: str) -> str:
    az_exe = shutil.which("az") or shutil.which("az.cmd") or "az"
    out = subprocess.check_output(
        [az_exe, "keyvault", "secret", "show", "--vault-name", vault, "--name", name, "--query", "value", "-o", "tsv"],
        text=True,
        stderr=subprocess.DEVNULL,
    )
    return out.strip()


def main() -> None:
    vault = "kv-azsuite-rs04"
    print("1/4 Fetching secrets from Key Vault (kv-azsuite-rs04)...")
    storage_conn = _kv_secret(vault, "storage-conn")
    search_key = _kv_secret(vault, "search-api-key")
    cosmos_key = _kv_secret(vault, "cosmos-key")

    settings = Settings(
        rag_backend="azure_search",
        embedder_kind="bge_small",
        fastembed_cache_dir="D:/azure-project-suite/.cache/fastembed",
        azure_search_endpoint="https://srch-azsuite-rs04.search.windows.net",
        azure_search_index="azsuite-rag-hnsw",
        azure_search_api_key=search_key,
        azure_cosmos_endpoint="https://cosmos-azsuite-rs04.documents.azure.com:443/",
        azure_cosmos_key=cosmos_key,
        azure_cosmos_database="ragdb",
        azure_cosmos_container="chunks",
        azure_storage_container="rag-corpus",
        azure_storage_connection_string=storage_conn,
    )

    chunks = get_corpus_chunks()
    print(f"2/4 Uploading {len(chunks)} chunks JSONL to Azure Blob Storage ({settings.azure_storage_container})...")
    with tempfile.TemporaryDirectory() as tmp:
        jsonl_path = export_corpus_jsonl(Path(tmp) / "azsuite_runbooks_v1.jsonl")
        blob_svc = BlobServiceClient.from_connection_string(storage_conn)
        blob_client = blob_svc.get_blob_client(
            container=settings.azure_storage_container,
            blob="azsuite_runbooks_v1.jsonl",
        )
        with jsonl_path.open("rb") as fh:
            blob_client.upload_blob(fh, overwrite=True)
        size_kb = round(jsonl_path.stat().st_size / 1024.0, 2)
        print(f"  [OK] Uploaded azsuite_runbooks_v1.jsonl ({size_kb} KB)")

    print("3/4 Loading BAAI/bge-small-en-v1.5 (384-dim ONNX cached on D:\\) and indexing Azure AI Search Free...")
    t0 = time.perf_counter()
    embedder = get_embedder("bge_small", settings.fastembed_cache_dir)
    search_ret = AzureSearchRetriever(settings, embedder)
    n_srch = search_ret.ensure_index_and_upload(chunks)
    print(f"  [OK] Azure AI Search '{settings.azure_search_index}': {n_srch}/{len(chunks)} docs indexed in {time.perf_counter()-t0:.1f}s")

    print("4/4 Provisioning Cosmos DB container (400 RU/s, DiskANN + Full-Text) & upserting chunks...")
    t1 = time.perf_counter()
    cosmos_ret = CosmosDiskANNRetriever(settings, embedder)
    n_cos = cosmos_ret.ensure_container_and_upload(chunks, offer_throughput=400)
    print(f"  [OK] Cosmos DB '{settings.azure_cosmos_database}/{settings.azure_cosmos_container}': {n_cos}/{len(chunks)} docs upserted in {time.perf_counter()-t1:.1f}s")

    # Wait briefly for Azure AI Search index flush
    time.sleep(3)
    print("Health checks:")
    print("  Search:", search_ret.health_check())
    print("  Cosmos:", cosmos_ret.health_check())


if __name__ == "__main__":
    main()
