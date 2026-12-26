from __future__ import annotations

import logging
import sqlite3
import time
from pathlib import Path
from typing import Any, Literal

import sqlglot

from app.config import Settings
from app.schemas import ColumnInfo, TableInfo
from app.services.seed_data import (
    SEED_DAILY_BUDGETS,
    SEED_MODEL_PRICING,
    SEED_SERVICE_SLOS,
    SQLITE_DDL,
    TABLE_METADATA,
    all_seed_events,
    gateway_event_to_row,
)

logger = logging.getLogger("az_sql_analyst.db")

# Transient Azure SQL Serverless error codes during auto-resume from paused state
_AZURE_SQL_TRANSIENT_CODES = (
    "40613",  # Database is not currently available (auto-resuming)
    "40197",
    "40501",
    "40540",
    "40615",
    "HYT00",
    "08S01",
)


class DatabaseExecutionError(Exception):
    """Raised when executing a validated SQL query fails."""


class SQLDatabaseService:
    """Dual SQLite (local/CI) and Always-Free Azure SQL Serverless read-only executor."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.backend: Literal["sqlite", "azure_sql"] = settings.db_backend
        self._sqlite_path: Path | None = None
        if self.backend == "sqlite":
            self._init_sqlite()

    def _init_sqlite(self) -> None:
        raw_path = self._settings.sqlite_db_path
        if raw_path == ":memory:":
            self._sqlite_path = Path(":memory:")
            self._mem_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._seed_sqlite_conn(self._mem_conn)
            return

        path = Path(raw_path)
        if not path.is_absolute():
            base = Path(__file__).resolve().parents[2]
            path = (base / raw_path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._sqlite_path = path
        with sqlite3.connect(str(path), timeout=self._settings.sql_timeout_seconds) as conn:
            self._seed_sqlite_conn(conn)

    def _seed_sqlite_conn(self, conn: sqlite3.Connection) -> None:
        conn.executescript(SQLITE_DDL)
        jsonl_path = Path(self._settings.f1_events_jsonl_path)
        if not jsonl_path.is_absolute():
            jsonl_path = (Path(__file__).resolve().parents[2] / jsonl_path).resolve()

        events = all_seed_events(jsonl_path)
        conn.executemany(
            """
            INSERT OR REPLACE INTO gateway_events VALUES (
                ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
            )
            """,
            [gateway_event_to_row(ev) for ev in events],
        )
        conn.executemany(
            "INSERT OR REPLACE INTO model_pricing_catalog VALUES (?,?,?,?,?,?,?)",
            SEED_MODEL_PRICING,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO service_slos VALUES (?,?,?,?,?,?)",
            SEED_SERVICE_SLOS,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO daily_cost_budgets VALUES (?,?,?,?,?)",
            SEED_DAILY_BUDGETS,
        )
        conn.commit()

    def _connect_sqlite(self) -> sqlite3.Connection:
        if hasattr(self, "_mem_conn"):
            return self._mem_conn
        assert self._sqlite_path is not None
        conn = sqlite3.connect(
            f"file:{self._sqlite_path}?mode=ro",
            uri=True,
            timeout=self._settings.sql_timeout_seconds,
        )
        return conn

    def _connect_azure_sql(self):
        if (
            not self._settings.azure_sql_server
            or not self._settings.azure_sql_user
            or not self._settings.azure_sql_password
        ):
            raise DatabaseExecutionError(
                "AZURE_SQL_SERVER, AZURE_SQL_USER, and AZURE_SQL_PASSWORD are required "
                "when DB_BACKEND=azure_sql"
            )

        # Prefer pyodbc when ODBC Driver 18 is installed; otherwise use pure-Python python-tds
        use_pyodbc = False
        try:
            import pyodbc

            use_pyodbc = self._settings.azure_sql_driver in pyodbc.drivers()
        except Exception:
            use_pyodbc = False

        last_err: Exception | None = None
        for attempt in range(1, self._settings.azure_sql_resume_retries + 1):
            try:
                if use_pyodbc:
                    import pyodbc

                    conn_str = (
                        f"DRIVER={{{self._settings.azure_sql_driver}}};"
                        f"SERVER={self._settings.azure_sql_server},1433;"
                        f"DATABASE={self._settings.azure_sql_database};"
                        f"UID={self._settings.azure_sql_user};"
                        f"PWD={self._settings.azure_sql_password};"
                        "Encrypt=yes;TrustServerCertificate=no;"
                        f"Connection Timeout={self._settings.sql_timeout_seconds};"
                        "ApplicationIntent=ReadOnly;"
                    )
                    conn = pyodbc.connect(conn_str, timeout=self._settings.sql_timeout_seconds)
                    conn.timeout = self._settings.sql_timeout_seconds
                    return conn

                import certifi
                import pytds

                return pytds.connect(
                    server=self._settings.azure_sql_server,
                    port=1433,
                    database=self._settings.azure_sql_database,
                    user=self._settings.azure_sql_user,
                    password=self._settings.azure_sql_password,
                    cafile=certifi.where(),
                    validate_host=True,
                    timeout=self._settings.sql_timeout_seconds,
                    login_timeout=self._settings.sql_timeout_seconds,
                    autocommit=True,
                )
            except Exception as exc:
                last_err = exc
                msg = str(exc)
                if any(code in msg for code in _AZURE_SQL_TRANSIENT_CODES):
                    backoff = min(2**attempt, 20)
                    logger.warning(
                        "Azure SQL Serverless resuming (attempt %d/%d); retrying in %ds",
                        attempt,
                        self._settings.azure_sql_resume_retries,
                        backoff,
                    )
                    time.sleep(backoff)
                    continue
                raise DatabaseExecutionError(f"Azure SQL connection failed: {exc}") from exc
        raise DatabaseExecutionError(
            f"Azure SQL failed after {self._settings.azure_sql_resume_retries} retries: {last_err}"
        )

    @staticmethod
    def transpile_tsql_to_sqlite(tsql: str) -> str:
        """Transpile validated T-SQL to SQLite SQL, stripping dbo. schema prefixes."""
        parsed = sqlglot.parse_one(tsql, read="tsql")
        for tbl in parsed.find_all(sqlglot.exp.Table):
            if (tbl.db or "").lower() == "dbo":
                tbl.set("db", None)
        return parsed.sql(dialect="sqlite")

    def execute_readonly(self, safe_tsql: str) -> tuple[list[str], list[dict[str, Any]], float]:
        """Execute an already-validated read-only T-SQL query."""
        start = time.perf_counter()
        if self.backend == "sqlite":
            sqlite_sql = self.transpile_tsql_to_sqlite(safe_tsql)
            conn = self._connect_sqlite()
            should_close = not hasattr(self, "_mem_conn")
            try:
                cur = conn.execute(sqlite_sql)
                cols = [desc[0] for desc in (cur.description or [])]
                raw_rows = cur.fetchall()
                rows = [dict(zip(cols, r, strict=False)) for r in raw_rows]
                elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
                return cols, rows, elapsed_ms
            except sqlite3.Error as exc:
                raise DatabaseExecutionError(f"SQLite execution error: {exc}") from exc
            finally:
                if should_close:
                    conn.close()

        conn = self._connect_azure_sql()
        try:
            cur = conn.cursor()
            cur.execute(safe_tsql)
            cols = [desc[0] for desc in (cur.description or [])]
            raw_rows = cur.fetchall()
            rows = [dict(zip(cols, list(r), strict=False)) for r in raw_rows]
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            return cols, rows, elapsed_ms
        except Exception as exc:
            raise DatabaseExecutionError(f"Azure SQL execution error: {exc}") from exc
        finally:
            conn.close()

    def list_tables(self) -> list[TableInfo]:
        infos: list[TableInfo] = []
        for table_name in self._settings.allowed_tables:
            meta = TABLE_METADATA[table_name]
            _, rows, _ = self.execute_readonly(
                f"SELECT COUNT(*) AS cnt FROM dbo.{table_name}"
            )
            row_count = int(rows[0]["cnt"]) if rows else 0
            cols = [
                ColumnInfo(
                    name=c[0],
                    data_type=c[1],
                    nullable=c[2],
                    description=c[3],
                )
                for c in meta["columns"]
            ]
            infos.append(
                TableInfo(
                    schema_name="dbo",
                    table_name=table_name,
                    row_count=row_count,
                    description=meta["description"],
                    columns=cols,
                )
            )
        return infos

    def is_ready(self) -> tuple[bool, str]:
        try:
            _, rows, _ = self.execute_readonly(
                "SELECT COUNT(*) AS cnt FROM dbo.gateway_events"
            )
            cnt = int(rows[0]["cnt"]) if rows else 0
            return True, f"{self.backend}_ready(gateway_events={cnt})"
        except Exception as exc:
            return False, f"{self.backend}_error:{exc}"
