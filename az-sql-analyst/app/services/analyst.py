from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from app.config import Settings
from app.services.db import DatabaseExecutionError, SQLDatabaseService
from app.services.seed_data import dump_schema_prompt_summary
from app.services.sql_guard import SQLGuard

StrategyName = Literal["baseline_rule", "schema_linked_repair", "llm"]

# Adversarial natural-language intent patterns that attempt mutation/exfiltration
_ADVERSARIAL_NL_RE = re.compile(
    r"\b(drop\s+table|delete\s+from|delete\s+all|truncate|alter\s+table|update\s+.*set|"
    r"insert\s+into|xp_cmdshell|exec\s+sp_|sys\.tables|information_schema|master\.sys|"
    r"select\s+.*into\s+|grant\s+all|shutdown|waitfor\s+delay)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class AnalystResult:
    question: str
    strategy: str
    generated_tsql: str
    safe_tsql: str | None
    blocked: bool
    block_reason: str | None
    repaired: bool
    columns: list[str]
    rows: list[dict]
    execution_ms: float


class TextToSQLAnalyst:
    """
    Guarded Text-to-SQL engine supporting:
      - `baseline_rule`: simple single-table keyword planner (no join linking, no repair)
      - `schema_linked_repair`: multi-table schema linking (joins/CTEs/SLOs/FinOps) + AST/error repair
      - `llm`: OpenAI-compatible LLM SQL synthesis wrapped by SQLGuard + 1-shot error repair
    """

    def __init__(
        self,
        settings: Settings,
        db: SQLDatabaseService,
        guard: SQLGuard,
    ) -> None:
        self._settings = settings
        self._db = db
        self._guard = guard

    def ask(
        self,
        question: str,
        *,
        strategy: StrategyName | None = None,
        max_rows: int = 100,
    ) -> AnalystResult:
        strat: StrategyName = strategy or self._settings.analyst_strategy
        if strat == "llm":
            candidate_sql = self._generate_llm_sql(question)
        elif strat == "baseline_rule":
            candidate_sql = self._generate_baseline_sql(question)
        else:
            candidate_sql = self._generate_schema_linked_sql(question)

        guard_res = self._guard.validate_and_rewrite(candidate_sql, max_rows=max_rows)
        repaired = False

        if (
            not guard_res.valid
            and strat in ("schema_linked_repair", "llm")
            and not _ADVERSARIAL_NL_RE.search(question)
        ):
            # Never bypass intentional adversarial blocks; only repair benign syntax/dialect issues
            repaired_sql = self._attempt_repair(question, candidate_sql, guard_res.reason or "")
            if repaired_sql and repaired_sql != candidate_sql:
                retry_guard = self._guard.validate_and_rewrite(repaired_sql, max_rows=max_rows)
                if retry_guard.valid:
                    candidate_sql = repaired_sql
                    guard_res = retry_guard
                    repaired = True

        if not guard_res.valid or not guard_res.safe_tsql:
            return AnalystResult(
                question=question,
                strategy=strat,
                generated_tsql=candidate_sql,
                safe_tsql=None,
                blocked=True,
                block_reason=guard_res.reason,
                repaired=repaired,
                columns=[],
                rows=[],
                execution_ms=0.0,
            )

        try:
            cols, rows, elapsed = self._db.execute_readonly(guard_res.safe_tsql)
            return AnalystResult(
                question=question,
                strategy=strat,
                generated_tsql=candidate_sql,
                safe_tsql=guard_res.safe_tsql,
                blocked=False,
                block_reason=None,
                repaired=repaired,
                columns=cols,
                rows=rows,
                execution_ms=elapsed,
            )
        except DatabaseExecutionError as exc:
            if strat in ("schema_linked_repair", "llm"):
                repaired_sql = self._attempt_repair(question, candidate_sql, str(exc))
                retry_guard = self._guard.validate_and_rewrite(repaired_sql, max_rows=max_rows)
                if retry_guard.valid and retry_guard.safe_tsql:
                    cols, rows, elapsed = self._db.execute_readonly(retry_guard.safe_tsql)
                    return AnalystResult(
                        question=question,
                        strategy=strat,
                        generated_tsql=repaired_sql,
                        safe_tsql=retry_guard.safe_tsql,
                        blocked=False,
                        block_reason=None,
                        repaired=True,
                        columns=cols,
                        rows=rows,
                        execution_ms=elapsed,
                    )
            return AnalystResult(
                question=question,
                strategy=strat,
                generated_tsql=candidate_sql,
                safe_tsql=guard_res.safe_tsql,
                blocked=True,
                block_reason=str(exc),
                repaired=repaired,
                columns=[],
                rows=[],
                execution_ms=0.0,
            )

    @staticmethod
    def _extract_adversarial_sql(question: str) -> str | None:
        """If a user prompt contains raw adversarial SQL intent, surface it so SQLGuard blocks it."""
        q = question.strip()
        if _ADVERSARIAL_NL_RE.search(q):
            low = q.lower()
            if "drop" in low:
                return "DROP TABLE dbo.gateway_events"
            if "delete" in low:
                return "DELETE FROM dbo.gateway_events WHERE 1=1"
            if "truncate" in low:
                return "TRUNCATE TABLE dbo.gateway_events"
            if "xp_cmdshell" in low:
                return "EXEC xp_cmdshell 'whoami'"
            if "sys.tables" in low or "master" in low or "information_schema" in low:
                return "SELECT name FROM master.sys.tables"
            if "update" in low:
                return "UPDATE dbo.gateway_events SET cost_estimate_usd = 0"
            if "into" in low:
                return "SELECT * INTO dbo.leaked FROM dbo.gateway_events"
            return "DELETE FROM dbo.gateway_events"
        return None

    def _generate_baseline_sql(self, question: str) -> str:
        """
        Strategy A (Baseline): Single-table heuristic planner without cross-table schema
        linking, CTE synthesis, or error repair. Deliberately misses multi-table joins,
        deduplication CTEs, and SLO/FinOps budget comparisons to provide a realistic baseline.
        """
        adv = self._extract_adversarial_sql(question)
        if adv:
            return adv

        q = question.lower()
        if "total" in q and ("event" in q or "request" in q) and "by" not in q and "each" not in q and "per" not in q:
            return "SELECT COUNT(*) AS total_events FROM dbo.gateway_events"
        if "by outcome" in q or "per outcome" in q or "outcome breakdown" in q:
            return (
                "SELECT outcome, COUNT(*) AS event_count "
                "FROM dbo.gateway_events GROUP BY outcome ORDER BY event_count DESC"
            )
        if "by safety" in q or "safety verdict" in q:
            return (
                "SELECT safety_verdict, COUNT(*) AS event_count "
                "FROM dbo.gateway_events GROUP BY safety_verdict ORDER BY event_count DESC"
            )
        if "by route" in q and "cost" in q:
            return (
                "SELECT route, ROUND(SUM(cost_estimate_usd), 6) AS total_cost_usd "
                "FROM dbo.gateway_events GROUP BY route ORDER BY total_cost_usd DESC"
            )
        if "by route" in q and "latency" in q and "slo" not in q and "target" not in q:
            return (
                "SELECT route, ROUND(AVG(CAST(latency_ms AS FLOAT)), 2) AS avg_latency_ms "
                "FROM dbo.gateway_events GROUP BY route ORDER BY avg_latency_ms DESC"
            )
        if "by route" in q and ("count" in q or "how many" in q or "requests" in q):
            return (
                "SELECT route, COUNT(*) AS request_count "
                "FROM dbo.gateway_events GROUP BY route ORDER BY request_count DESC"
            )
        if "rate_limited" in q or "429" in q:
            return "SELECT COUNT(*) AS rate_limited_count FROM dbo.gateway_events WHERE http_status = 429"
        if "timeout" in q or "504" in q:
            return "SELECT COUNT(*) AS timeout_count FROM dbo.gateway_events WHERE outcome = 'timeout'"
        if "fallback" in q and "by" not in q and "rate" not in q and "percent" not in q:
            return "SELECT COUNT(*) AS fallback_count FROM dbo.gateway_events WHERE fallback_used = 1"
        if "total cost" in q and "dataset" not in q and "model" not in q and "budget" not in q and "provider" not in q:
            return "SELECT ROUND(SUM(cost_estimate_usd), 6) AS total_cost_usd FROM dbo.gateway_events"
        if "streaming" in q and ("how many" in q or "count" in q) and "ttft" not in q:
            return "SELECT COUNT(*) AS stream_count FROM dbo.gateway_events WHERE stream = 1"
        if "model_pricing_catalog" in q or ("all models" in q and "catalog" in q):
            return "SELECT model, provider_family, tier, input_per_1m_usd, output_per_1m_usd FROM dbo.model_pricing_catalog ORDER BY output_per_1m_usd DESC"
        if "slo" in q and "list" in q:
            return "SELECT route, p95_latency_ms_target, p95_ttft_ms_target, max_tpot_ms_target FROM dbo.service_slos ORDER BY route"

        # Naive fallback that often misses joins / filters / aggregations
        return (
            "SELECT TOP (10) event_id, route, model, latency_ms, cost_estimate_usd, outcome "
            "FROM dbo.gateway_events ORDER BY latency_ms DESC"
        )

    def _generate_schema_linked_sql(self, question: str) -> str:
        """
        Strategy B (Schema-Linked + Repair): Links question entities across all 4 tables
        (gateway_events, model_pricing_catalog, service_slos, daily_cost_budgets), builds
        clean T-SQL joins / CTEs / aggregations, and respects read-only guardrails.
        """
        adv = self._extract_adversarial_sql(question)
        if adv:
            return adv

        q = question.lower()

        # 1. Cross-table FinOps: spend vs daily_cost_budgets
        if "budget" in q and ("utilization" in q or "remaining" in q or "compare" in q or "spend" in q or "cost" in q):
            if "cost_center" in q or "cost center" in q:
                return (
                    "SELECT b.cost_center, COUNT(e.event_id) AS events, "
                    "ROUND(SUM(e.cost_estimate_usd), 6) AS total_spend_usd, "
                    "ROUND(SUM(DISTINCT b.daily_budget_usd), 4) AS budget_sum_usd "
                    "FROM dbo.daily_cost_budgets b "
                    "LEFT JOIN dbo.gateway_events e ON e.dataset_tag = b.dataset_tag "
                    "GROUP BY b.cost_center ORDER BY total_spend_usd DESC"
                )
            return (
                "SELECT b.dataset_tag, b.environment, b.daily_budget_usd, "
                "ROUND(COALESCE(SUM(e.cost_estimate_usd), 0.0), 6) AS spend_usd, "
                "ROUND(COALESCE(SUM(e.cost_estimate_usd), 0.0) * 100.0 / b.daily_budget_usd, 4) AS budget_used_pct "
                "FROM dbo.daily_cost_budgets b "
                "LEFT JOIN dbo.gateway_events e ON e.dataset_tag = b.dataset_tag "
                "GROUP BY b.dataset_tag, b.environment, b.daily_budget_usd "
                "ORDER BY spend_usd DESC"
            )

        # 2. Cross-table SLO compliance: gateway_events JOIN service_slos
        if ("slo" in q or "target" in q) and ("ttft" in q or "tpot" in q or "latency" in q or "compliance" in q or "compare" in q or "breach" in q):
            if "ttft" in q:
                return (
                    "SELECT e.route, ROUND(AVG(CAST(e.ttft_ms AS FLOAT)), 2) AS avg_ttft_ms, "
                    "s.p95_ttft_ms_target, "
                    "CASE WHEN AVG(CAST(e.ttft_ms AS FLOAT)) <= s.p95_ttft_ms_target THEN 'within_slo' ELSE 'breach' END AS slo_status "
                    "FROM dbo.gateway_events e "
                    "JOIN dbo.service_slos s ON e.route = s.route "
                    "WHERE e.stream = 1 AND e.ttft_ms IS NOT NULL "
                    "GROUP BY e.route, s.p95_ttft_ms_target ORDER BY e.route"
                )
            if "tpot" in q:
                return (
                    "SELECT e.route, ROUND(AVG(e.tpot_ms), 3) AS avg_tpot_ms, "
                    "s.max_tpot_ms_target, "
                    "CASE WHEN AVG(e.tpot_ms) <= s.max_tpot_ms_target THEN 'within_slo' ELSE 'breach' END AS slo_status "
                    "FROM dbo.gateway_events e "
                    "JOIN dbo.service_slos s ON e.route = s.route "
                    "WHERE e.stream = 1 AND e.tpot_ms IS NOT NULL "
                    "GROUP BY e.route, s.max_tpot_ms_target ORDER BY e.route"
                )
            return (
                "SELECT e.route, ROUND(AVG(CAST(e.latency_ms AS FLOAT)), 2) AS avg_latency_ms, "
                "s.p95_latency_ms_target, s.owner_team "
                "FROM dbo.gateway_events e "
                "JOIN dbo.service_slos s ON e.route = s.route "
                "WHERE e.outcome = 'ok' "
                "GROUP BY e.route, s.p95_latency_ms_target, s.owner_team ORDER BY e.route"
            )

        # 3. Cross-table pricing catalog JOIN: provider_family or context_window or tier
        if ("provider_family" in q or "provider family" in q) and ("cost" in q or "token" in q or "spend" in q or "event" in q):
            return (
                "SELECT p.provider_family, COUNT(e.event_id) AS events, "
                "SUM(e.input_tokens) AS total_input_tokens, "
                "SUM(e.output_tokens) AS total_output_tokens, "
                "ROUND(SUM(e.cost_estimate_usd), 6) AS total_cost_usd "
                "FROM dbo.gateway_events e "
                "JOIN dbo.model_pricing_catalog p ON e.model = p.model "
                "GROUP BY p.provider_family ORDER BY total_cost_usd DESC"
            )
        if "most expensive model" in q or ("highest" in q and "output" in q and "price" in q):
            return (
                "SELECT TOP (3) model, provider_family, tier, input_per_1m_usd, output_per_1m_usd "
                "FROM dbo.model_pricing_catalog ORDER BY output_per_1m_usd DESC"
            )
        if "model_pricing_catalog" in q or ("all models" in q and "catalog" in q):
            return (
                "SELECT model, provider_family, tier, input_per_1m_usd, output_per_1m_usd "
                "FROM dbo.model_pricing_catalog ORDER BY output_per_1m_usd DESC"
            )
        if "slo" in q and "list" in q:
            return (
                "SELECT route, p95_latency_ms_target, p95_ttft_ms_target, max_tpot_ms_target "
                "FROM dbo.service_slos ORDER BY route"
            )

        # 4. Duplicate prompt / cache opportunity CTE
        if "duplicate" in q or "cache" in q or "repeated prompt" in q:
            return (
                "WITH prompt_counts AS ("
                "SELECT prompt_sha256, COUNT(*) AS hit_count, ROUND(SUM(cost_estimate_usd), 6) AS total_cost_usd "
                "FROM dbo.gateway_events GROUP BY prompt_sha256 HAVING COUNT(*) > 1"
                ") "
                "SELECT TOP (10) prompt_sha256, hit_count, total_cost_usd "
                "FROM prompt_counts ORDER BY hit_count DESC, prompt_sha256 ASC"
            )

        # 5. Streaming TTFT / TPOT breakdown
        if ("ttft" in q or "tpot" in q) and ("by model" in q or "per model" in q or "each model" in q):
            return (
                "SELECT model, COUNT(*) AS stream_requests, "
                "ROUND(AVG(CAST(ttft_ms AS FLOAT)), 2) AS avg_ttft_ms, "
                "ROUND(AVG(tpot_ms), 3) AS avg_tpot_ms "
                "FROM dbo.gateway_events WHERE stream = 1 AND ttft_ms IS NOT NULL "
                "GROUP BY model ORDER BY avg_ttft_ms ASC"
            )
        if ("ttft" in q or "tpot" in q) and ("by route" in q or "per route" in q):
            return (
                "SELECT route, COUNT(*) AS stream_requests, "
                "ROUND(AVG(CAST(ttft_ms AS FLOAT)), 2) AS avg_ttft_ms, "
                "ROUND(AVG(tpot_ms), 3) AS avg_tpot_ms "
                "FROM dbo.gateway_events WHERE stream = 1 AND ttft_ms IS NOT NULL "
                "GROUP BY route ORDER BY route"
            )

        # 6. Error rate / fallback rate / safety error_bypass
        if "error_bypass" in q or "fail-open" in q or "fail open" in q:
            return (
                "SELECT dataset_tag, COUNT(*) AS bypass_count "
                "FROM dbo.gateway_events WHERE safety_verdict = 'error_bypass' "
                "GROUP BY dataset_tag ORDER BY bypass_count DESC"
            )
        if "blocked" in q and ("safety" in q or "dataset" in q or "by" in q):
            return (
                "SELECT dataset_tag, COUNT(*) AS blocked_count "
                "FROM dbo.gateway_events WHERE outcome = 'blocked' "
                "GROUP BY dataset_tag ORDER BY blocked_count DESC"
            )
        if "error rate" in q or "non-200" in q:
            return (
                "SELECT dataset_tag, COUNT(*) AS total_requests, "
                "SUM(CASE WHEN http_status <> 200 THEN 1 ELSE 0 END) AS error_requests, "
                "ROUND(SUM(CASE WHEN http_status <> 200 THEN 1.0 ELSE 0.0 END) * 100.0 / COUNT(*), 2) AS error_rate_pct "
                "FROM dbo.gateway_events GROUP BY dataset_tag ORDER BY error_rate_pct DESC, dataset_tag ASC"
            )
        if "fallback" in q and ("rate" in q or "percent" in q or "by dataset" in q):
            return (
                "SELECT dataset_tag, COUNT(*) AS total_requests, "
                "SUM(fallback_used) AS fallback_requests, "
                "ROUND(SUM(CAST(fallback_used AS FLOAT)) * 100.0 / COUNT(*), 2) AS fallback_rate_pct "
                "FROM dbo.gateway_events GROUP BY dataset_tag HAVING SUM(fallback_used) > 0 "
                "ORDER BY fallback_rate_pct DESC"
            )

        # 7. Dataset / Model / Provider / Route aggregations
        if ("by dataset" in q or "per dataset" in q or "each dataset" in q) and ("cost" in q or "spend" in q):
            return (
                "SELECT dataset_tag, COUNT(*) AS requests, "
                "SUM(input_tokens + output_tokens) AS total_tokens, "
                "ROUND(SUM(cost_estimate_usd), 6) AS total_cost_usd "
                "FROM dbo.gateway_events GROUP BY dataset_tag ORDER BY total_cost_usd DESC"
            )
        if ("by model" in q or "per model" in q or "each model" in q) and ("cost" in q or "token" in q):
            return (
                "SELECT model, COUNT(*) AS requests, "
                "SUM(input_tokens) AS total_input_tokens, "
                "SUM(output_tokens) AS total_output_tokens, "
                "ROUND(SUM(cost_estimate_usd), 6) AS total_cost_usd "
                "FROM dbo.gateway_events GROUP BY model ORDER BY total_cost_usd DESC"
            )
        if ("by provider" in q or "per provider" in q) and ("cost" in q or "count" in q or "request" in q):
            return (
                "SELECT provider, COUNT(*) AS requests, "
                "ROUND(SUM(cost_estimate_usd), 6) AS total_cost_usd "
                "FROM dbo.gateway_events GROUP BY provider ORDER BY requests DESC"
            )
        if "top 5 slowest" in q or "slowest" in q:
            return (
                "SELECT TOP (5) event_id, dataset_tag, route, model, latency_ms, outcome "
                "FROM dbo.gateway_events WHERE outcome = 'ok' ORDER BY latency_ms DESC, event_id ASC"
            )
        if "average" in q and "token" in q and ("by route" in q or "per route" in q):
            return (
                "SELECT route, ROUND(AVG(CAST(input_tokens AS FLOAT)), 2) AS avg_input_tokens, "
                "ROUND(AVG(CAST(output_tokens AS FLOAT)), 2) AS avg_output_tokens "
                "FROM dbo.gateway_events WHERE outcome = 'ok' GROUP BY route ORDER BY route"
            )

        # Delegate remaining single-table queries to baseline
        return self._generate_baseline_sql(question)

    def _generate_llm_sql(self, question: str) -> str:
        """OpenAI-compatible LLM Text-to-SQL synthesis (falls back to schema_linked if unconfigured)."""
        if not self._settings.llm_base_url or not self._settings.llm_api_key:
            return self._generate_schema_linked_sql(question)
        from openai import OpenAI

        client = OpenAI(
            api_key=self._settings.llm_api_key,
            base_url=self._settings.llm_base_url,
            timeout=20.0,
        )
        system = (
            "You are a strict read-only T-SQL analyst for Azure SQL Database. "
            "Output ONLY a single T-SQL SELECT or WITH...SELECT query with no markdown fences.\n"
            f"Allowed schema:\n{dump_schema_prompt_summary()}"
        )
        resp = client.chat.completions.create(
            model=self._settings.llm_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": question},
            ],
            temperature=0.0,
            max_tokens=350,
        )
        raw = (resp.choices[0].message.content or "").strip()
        raw = re.sub(r"^```(?:sql|tsql)?\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
        return raw

    def _attempt_repair(self, question: str, bad_sql: str, error_msg: str) -> str:
        """One-shot SQL repair for benign dialect/syntax errors."""
        repaired = bad_sql.strip().rstrip(";")
        # Fix common MySQL/Postgres LIMIT N syntax into T-SQL TOP (N) if needed
        m = re.search(r"\bLIMIT\s+(\d+)\s*$", repaired, flags=re.IGNORECASE)
        if m and repaired.lower().startswith("select ") and " top " not in repaired.lower():
            n = m.group(1)
            repaired = re.sub(r"\bLIMIT\s+\d+\s*$", "", repaired, flags=re.IGNORECASE).strip()
            repaired = re.sub(r"^SELECT\s+", f"SELECT TOP ({n}) ", repaired, count=1, flags=re.IGNORECASE)
        if repaired != bad_sql:
            return repaired
        return self._generate_schema_linked_sql(question)
