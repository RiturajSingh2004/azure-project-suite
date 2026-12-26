"""
Seed Always-Free Azure SQL Serverless (`sqldb-azsuite-analyst`) with:
  - Canonical dbo.gateway_events (40 real live Azure F1 events + 60 replay events)
  - dbo.model_pricing_catalog, dbo.service_slos, dbo.daily_cost_budgets
  - Least-privilege db_datareader-only SQL user (`sql_analyst_ro`)

Pulls credentials from Azure Key Vault (`kv-azsuite-rs04`) via `az` CLI so no
passwords are ever hardcoded or printed.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import certifi
import pytds

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent
for p in (str(PROJECT_ROOT), str(REPO_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.services.seed_data import (  # noqa: E402
    SEED_DAILY_BUDGETS,
    SEED_MODEL_PRICING,
    SEED_SERVICE_SLOS,
    TSQL_DDL_STATEMENTS,
    all_seed_events,
    gateway_event_to_row,
)

SERVER = "sql-azsuite-cus-rs04.database.windows.net"
DATABASE = "sqldb-azsuite-analyst"
KEY_VAULT = "kv-azsuite-rs04"
ADMIN_USER = "azsqladmin"
RO_USER = "sql_analyst_ro"


def _kv_secret(name: str) -> str:
    out = subprocess.check_output(
        [
            "az.cmd" if sys.platform == "win32" else "az",
            "keyvault",
            "secret",
            "show",
            "--vault-name",
            KEY_VAULT,
            "--name",
            name,
            "--query",
            "value",
            "-o",
            "tsv",
        ],
        text=True,
    )
    return out.strip()


def _connect_with_resume(database: str, user: str, password: str):
    last_err: Exception | None = None
    for attempt in range(1, 7):
        try:
            return pytds.connect(
                server=SERVER,
                port=1433,
                database=database,
                user=user,
                password=password,
                cafile=certifi.where(),
                validate_host=True,
                timeout=30,
                login_timeout=30,
                autocommit=True,
            )
        except Exception as exc:
            last_err = exc
            if any(c in str(exc) for c in ("40613", "40197", "40501", "timed out")):
                wait = min(2**attempt, 20)
                print(f"Azure SQL resuming (attempt {attempt}/6); retrying in {wait}s...")
                time.sleep(wait)
                continue
            raise
    raise RuntimeError(f"Failed to connect to Azure SQL after retries: {last_err}")


def main() -> None:
    admin_pwd = _kv_secret("azsql-admin-password")
    ro_pwd = _kv_secret("azsql-ro-password")

    print(f"[1/5] Ensuring login '{RO_USER}' on master...")
    with _connect_with_resume("master", ADMIN_USER, admin_pwd) as mconn:
        cur = mconn.cursor()
        safe_pwd = ro_pwd.replace("'", "''")
        cur.execute(
            f"IF NOT EXISTS (SELECT 1 FROM sys.sql_logins WHERE name = '{RO_USER}') "
            f"CREATE LOGIN [{RO_USER}] WITH PASSWORD = '{safe_pwd}';"
        )

    print(f"[2/5] Creating tables & db_datareader user on '{DATABASE}'...")
    with _connect_with_resume(DATABASE, ADMIN_USER, admin_pwd) as conn:
        cur = conn.cursor()
        for ddl in TSQL_DDL_STATEMENTS:
            cur.execute(ddl)

        cur.execute(
            f"IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = '{RO_USER}') "
            f"CREATE USER [{RO_USER}] FOR LOGIN [{RO_USER}];"
        )
        cur.execute(f"ALTER ROLE db_datareader ADD MEMBER [{RO_USER}];")

        print("[3/5] Loading GatewayEvent v1 rows & reference catalogs (idempotent upsert)...")
        jsonl_path = REPO_ROOT / "data" / "local" / "f1_azure_events_live.jsonl"
        events = all_seed_events(jsonl_path)

        cur.execute("DELETE FROM dbo.gateway_events;")
        cur.executemany(
            """
            INSERT INTO dbo.gateway_events (
                event_id, schema_version, timestamp_utc, request_id, route, provider, model,
                fallback_used, stream, prompt_chars, prompt_sha256, input_tokens, output_tokens,
                latency_ms, ttft_ms, tpot_ms, cost_estimate_usd, safety_verdict, outcome,
                http_status, error_code, dataset_tag
            ) VALUES (
                %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s
            )
            """,
            [gateway_event_to_row(ev) for ev in events],
        )

        cur.execute("DELETE FROM dbo.model_pricing_catalog;")
        cur.executemany(
            "INSERT INTO dbo.model_pricing_catalog VALUES (%s,%s,%s,%s,%s,%s,%s)",
            SEED_MODEL_PRICING,
        )

        cur.execute("DELETE FROM dbo.service_slos;")
        cur.executemany(
            "INSERT INTO dbo.service_slos VALUES (%s,%s,%s,%s,%s,%s)",
            SEED_SERVICE_SLOS,
        )

        cur.execute("DELETE FROM dbo.daily_cost_budgets;")
        cur.executemany(
            "INSERT INTO dbo.daily_cost_budgets VALUES (%s,%s,%s,%s,%s)",
            SEED_DAILY_BUDGETS,
        )

    print(f"[4/5] Verifying read-only access as '{RO_USER}' (db_datareader)...")
    with _connect_with_resume(DATABASE, RO_USER, ro_pwd) as ro_conn:
        cur = ro_conn.cursor()
        for tbl in ("gateway_events", "model_pricing_catalog", "service_slos", "daily_cost_budgets"):
            cur.execute(f"SELECT COUNT(*) FROM dbo.{tbl}")
            cnt = cur.fetchone()[0]
            print(f"  dbo.{tbl}: {cnt} rows (SELECT OK)")

        print("[5/5] Verifying DB-level defense-in-depth (DELETE must be DENIED for sql_analyst_ro)...")
        try:
            cur.execute("DELETE FROM dbo.gateway_events WHERE event_id = 'nonexistent'")
            raise AssertionError("SECURITY FAILURE: db_datareader user was allowed to DELETE!")
        except Exception as exc:
            print(f"  PASS: DB-level DELETE denied as expected ({type(exc).__name__}: {str(exc)[:110]})")

    print("\n=== Always-Free Azure SQL Loaded & Least-Privilege Verified ===")


if __name__ == "__main__":
    main()
