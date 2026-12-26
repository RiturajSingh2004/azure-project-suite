"""
Runs the LIVE F3 2-way vector retrieval benchmark & live F2+F3 multi-tool agent verification:
  1. Loads search-api-key, cosmos-key, and azsql-ro-password safely from kv-azsuite-rs04
  2. Executes the 36-query benchmark across LIVE Azure AI Search Free (HNSW+BM25) AND
     LIVE Azure Cosmos DB NoSQL Free (DiskANN+BM25, recording exact RU/query charges)
  3. Writes evals/benchmark_report.md + evals/benchmark_results.json
  4. Runs an in-process F2 (az-sql-analyst) TestClient backed by LIVE Always-Free Azure SQL
     and executes hybrid multi-tool F3 + F2 agent queries end-to-end!
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import Settings  # noqa: E402
from app.services.agent import F2SqlClient, MultiToolAgent  # noqa: E402
from app.services.retrievers import build_retriever  # noqa: E402
from evals.run_benchmark import DEFAULT_JSON_PATH, DEFAULT_REPORT_PATH, run_benchmark  # noqa: E402


def _kv_secret(vault: str, name: str) -> str:
    az_exe = shutil.which("az") or shutil.which("az.cmd") or "az"
    out = subprocess.check_output(
        [az_exe, "keyvault", "secret", "show", "--vault-name", vault, "--name", name, "--query", "value", "-o", "tsv"],
        text=True,
        stderr=subprocess.DEVNULL,
    )
    return out.strip()


class LiveF2SubprocessClient(F2SqlClient):
    """Invokes F2 az-sql-analyst against LIVE Always-Free Azure SQL via its isolated .venv."""

    def __init__(self, azsql_ro_password: str) -> None:
        super().__init__(base_url="live://az-sql-analyst")
        self._ro_pw = azsql_ro_password

    def ask(self, question: str, strategy: str = "schema_linked_repair") -> dict:
        f2_dir = REPO_ROOT / "az-sql-analyst"
        f2_py = f2_dir / ".venv" / "Scripts" / "python.exe"
        env = os.environ.copy()
        env["DB_BACKEND"] = "azure_sql"
        env["AZURE_SQL_SERVER"] = "sql-azsuite-cus-rs04.database.windows.net"
        env["AZURE_SQL_DATABASE"] = "sqldb-azsuite-analyst"
        env["AZURE_SQL_USER"] = "sql_analyst_ro"
        env["AZURE_SQL_PASSWORD"] = self._ro_pw
        env["PYTHONPATH"] = f"{f2_dir};{REPO_ROOT}"

        code = (
            "import json, sys\n"
            "from fastapi.testclient import TestClient\n"
            "from app.main import create_app\n"
            "from app.config import Settings\n"
            "with TestClient(create_app(Settings())) as c:\n"
            "    r = c.post('/v1/ask', json={'question': sys.argv[1], 'strategy': sys.argv[2], 'max_rows': 10})\n"
            "    assert r.status_code == 200, r.text\n"
            "    print(json.dumps(r.json()))\n"
        )
        out = subprocess.check_output(
            [str(f2_py), "-c", code, question, strategy],
            cwd=str(f2_dir),
            env=env,
            text=True,
            stderr=subprocess.DEVNULL,
        )
        # Take the final JSON line
        for line in reversed(out.strip().splitlines()):
            if line.strip().startswith("{"):
                return json.loads(line)
        raise RuntimeError(f"Unexpected F2 output: {out[-300:]}")


def main() -> None:
    vault = "kv-azsuite-rs04"
    print("=== 1/3 Loading F3 & F2 credentials from kv-azsuite-rs04 ===")
    search_key = _kv_secret(vault, "search-api-key")
    cosmos_key = _kv_secret(vault, "cosmos-key")
    azsql_ro_pw = _kv_secret(vault, "azsql-ro-password")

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
    )

    print("\n=== 2/3 Running LIVE 36-Query 2-Way Benchmark (Azure AI Search Free vs Cosmos DB Free DiskANN) ===")
    payload = run_benchmark(
        ["azure_search", "cosmos_diskann"],
        settings=settings,
        report_path=DEFAULT_REPORT_PATH,
        json_path=DEFAULT_JSON_PATH,
    )
    for key, r in payload["results"].items():
        ru = f"{r['ru_mean']:.2f} RU" if r["ru_mean"] is not None else "N/A"
        print(
            f"  {key:28s} | R@3={r['recall_at_3'][0]*100:5.1f}% | R@5={r['recall_at_5'][0]*100:5.1f}% "
            f"| MRR@5={r['mrr_at_5'][0]*100:5.1f}% | nDCG@5={r['ndcg_at_5'][0]*100:5.1f}% "
            f"| p50={r['latency_p50_ms']:5.1f}ms | p95={r['latency_p95_ms']:5.1f}ms | {ru}"
        )

    print("\n=== 3/3 Running LIVE Multi-Tool Agent (F3 RAG + LIVE F2 Always-Free Azure SQL) ===")
    f2_client = LiveF2SubprocessClient(azsql_ro_pw)
    for backend in ("azure_search", "cosmos_diskann"):
        ret = build_retriever(settings, backend=backend)
        agent = MultiToolAgent(retriever=ret, settings=settings, f2_client=f2_client)
        q = (
            "Compare actual average TTFT by route against service SLO targets and explain "
            "the SRE runbook remediation when fast route TTFT exceeds 180 ms."
        )
        ans = agent.ask(q, mode="hybrid_rrf", top_k=3, enable_f2_sql=True)
        print(f"\n--- Live Multi-Tool Agent ({backend} + Live F2 Azure SQL) ---")
        print(f"  route={ans.route} | citations={ans.citations} | groundedness={ans.groundedness_score} | total_ms={ans.total_latency_ms}")
        for tc in ans.tool_calls:
            print(f"  tool={tc.tool_name} ({tc.backend}) ok={tc.ok} latency={tc.latency_ms}ms ru={tc.ru_charge} detail={tc.detail}")
        print(f"  answer_preview={ans.answer[:280].replace(chr(10), ' ')}...")


if __name__ == "__main__":
    main()
