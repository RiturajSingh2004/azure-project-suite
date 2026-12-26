from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from shared.schemas.gateway_event import GatewayEvent, estimate_cost_usd

TABLE_METADATA: dict[str, dict[str, Any]] = {
    "gateway_events": {
        "description": (
            "Canonical GatewayEvent v1 telemetry emitted by F1 (az-llm-gateway): "
            "routes, models, TTFT/TPOT latency, token counts, cost estimates, safety verdicts, and outcomes."
        ),
        "columns": [
            ("event_id", "NVARCHAR(64)", False, "Unique event identifier (PK)"),
            ("schema_version", "NVARCHAR(16)", False, "Contract version ('1.0')"),
            ("timestamp_utc", "NVARCHAR(64)", False, "UTC ISO-8601 event timestamp"),
            ("request_id", "NVARCHAR(64)", False, "Correlation request ID"),
            ("route", "NVARCHAR(16)", False, "Logical route: 'fast' or 'strong'"),
            ("provider", "NVARCHAR(32)", False, "Upstream provider: 'mock', 'foundry', 'github_models'"),
            ("model", "NVARCHAR(64)", False, "Resolved model identifier"),
            ("fallback_used", "INT", False, "1 if secondary fallback route was used, else 0"),
            ("stream", "INT", False, "1 for SSE streaming (/v1/chat/stream), else 0"),
            ("prompt_chars", "INT", False, "Character length of user prompt (raw text not logged)"),
            ("prompt_sha256", "NVARCHAR(64)", False, "SHA-256 hash of prompt for dedup/caching"),
            ("input_tokens", "INT", False, "Prompt tokens consumed"),
            ("output_tokens", "INT", False, "Completion tokens generated"),
            ("latency_ms", "INT", False, "End-to-end request latency in milliseconds"),
            ("ttft_ms", "INT", True, "Time to first token in ms (streaming requests)"),
            ("tpot_ms", "FLOAT", True, "Time per output token in ms/token (streaming requests)"),
            ("cost_estimate_usd", "FLOAT", False, "Estimated USD inference cost"),
            ("safety_verdict", "NVARCHAR(32)", False, "'allow', 'block', 'skipped', or 'error_bypass'"),
            ("outcome", "NVARCHAR(32)", False, "'ok', 'blocked', 'rate_limited', 'timeout', 'upstream_error'"),
            ("http_status", "INT", False, "HTTP status code returned (200, 400, 429, 502, 504)"),
            ("error_code", "NVARCHAR(64)", True, "Structured error code when outcome != 'ok'"),
            ("dataset_tag", "NVARCHAR(64)", True, "Evaluation/workload tag (e.g., 'smoke_test', 'gsm8k', 'mbpp')"),
        ],
    },
    "model_pricing_catalog": {
        "description": "Reference catalog of model families, tiers, context windows, and per-1M token USD rates.",
        "columns": [
            ("model", "NVARCHAR(64)", False, "Model identifier joining gateway_events.model (PK)"),
            ("provider_family", "NVARCHAR(32)", False, "Provider family (OpenAI, Meta, Microsoft, Mock)"),
            ("tier", "NVARCHAR(16)", False, "Routing tier: 'fast' or 'strong'"),
            ("input_per_1m_usd", "FLOAT", False, "Input price per 1M tokens in USD"),
            ("output_per_1m_usd", "FLOAT", False, "Output price per 1M tokens in USD"),
            ("context_window", "INT", False, "Maximum context window in tokens"),
            ("supports_streaming", "INT", False, "1 if SSE streaming supported"),
        ],
    },
    "service_slos": {
        "description": "Production latency, TTFT, TPOT, and error-rate SLO targets per gateway route.",
        "columns": [
            ("route", "NVARCHAR(16)", False, "Gateway route ('fast' or 'strong') (PK)"),
            ("p95_latency_ms_target", "INT", False, "Target p95 end-to-end latency in ms"),
            ("p95_ttft_ms_target", "INT", False, "Target p95 time-to-first-token in ms"),
            ("max_tpot_ms_target", "FLOAT", False, "Maximum allowed TPOT in ms/token"),
            ("max_error_rate_pct", "FLOAT", False, "Maximum allowed non-200 error rate (%)"),
            ("owner_team", "NVARCHAR(64)", False, "Owning engineering team"),
        ],
    },
    "daily_cost_budgets": {
        "description": "Daily FinOps cost budgets and alert thresholds per workload dataset_tag.",
        "columns": [
            ("dataset_tag", "NVARCHAR(64)", False, "Workload tag joining gateway_events.dataset_tag (PK)"),
            ("environment", "NVARCHAR(32)", False, "Environment ('free-track', 'eval', 'staging')"),
            ("daily_budget_usd", "FLOAT", False, "Hard daily budget limit in USD"),
            ("alert_threshold_pct", "INT", False, "Alert threshold percentage (e.g. 80)"),
            ("cost_center", "NVARCHAR(32)", False, "FinOps cost center code"),
        ],
    },
}

SQLITE_DDL = """
CREATE TABLE IF NOT EXISTS gateway_events (
    event_id TEXT PRIMARY KEY,
    schema_version TEXT NOT NULL,
    timestamp_utc TEXT NOT NULL,
    request_id TEXT NOT NULL,
    route TEXT NOT NULL,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    fallback_used INTEGER NOT NULL,
    stream INTEGER NOT NULL,
    prompt_chars INTEGER NOT NULL,
    prompt_sha256 TEXT NOT NULL,
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL,
    latency_ms INTEGER NOT NULL,
    ttft_ms INTEGER,
    tpot_ms REAL,
    cost_estimate_usd REAL NOT NULL,
    safety_verdict TEXT NOT NULL,
    outcome TEXT NOT NULL,
    http_status INTEGER NOT NULL,
    error_code TEXT,
    dataset_tag TEXT
);

CREATE TABLE IF NOT EXISTS model_pricing_catalog (
    model TEXT PRIMARY KEY,
    provider_family TEXT NOT NULL,
    tier TEXT NOT NULL,
    input_per_1m_usd REAL NOT NULL,
    output_per_1m_usd REAL NOT NULL,
    context_window INTEGER NOT NULL,
    supports_streaming INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS service_slos (
    route TEXT PRIMARY KEY,
    p95_latency_ms_target INTEGER NOT NULL,
    p95_ttft_ms_target INTEGER NOT NULL,
    max_tpot_ms_target REAL NOT NULL,
    max_error_rate_pct REAL NOT NULL,
    owner_team TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_cost_budgets (
    dataset_tag TEXT PRIMARY KEY,
    environment TEXT NOT NULL,
    daily_budget_usd REAL NOT NULL,
    alert_threshold_pct INTEGER NOT NULL,
    cost_center TEXT NOT NULL
);
"""

TSQL_DDL_STATEMENTS: tuple[str, ...] = (
    """
    IF OBJECT_ID('dbo.gateway_events', 'U') IS NULL
    CREATE TABLE dbo.gateway_events (
        event_id NVARCHAR(64) NOT NULL PRIMARY KEY,
        schema_version NVARCHAR(16) NOT NULL,
        timestamp_utc NVARCHAR(64) NOT NULL,
        request_id NVARCHAR(64) NOT NULL,
        route NVARCHAR(16) NOT NULL,
        provider NVARCHAR(32) NOT NULL,
        model NVARCHAR(64) NOT NULL,
        fallback_used INT NOT NULL,
        stream INT NOT NULL,
        prompt_chars INT NOT NULL,
        prompt_sha256 NVARCHAR(64) NOT NULL,
        input_tokens INT NOT NULL,
        output_tokens INT NOT NULL,
        latency_ms INT NOT NULL,
        ttft_ms INT NULL,
        tpot_ms FLOAT NULL,
        cost_estimate_usd FLOAT NOT NULL,
        safety_verdict NVARCHAR(32) NOT NULL,
        outcome NVARCHAR(32) NOT NULL,
        http_status INT NOT NULL,
        error_code NVARCHAR(64) NULL,
        dataset_tag NVARCHAR(64) NULL
    );
    """,
    """
    IF OBJECT_ID('dbo.model_pricing_catalog', 'U') IS NULL
    CREATE TABLE dbo.model_pricing_catalog (
        model NVARCHAR(64) NOT NULL PRIMARY KEY,
        provider_family NVARCHAR(32) NOT NULL,
        tier NVARCHAR(16) NOT NULL,
        input_per_1m_usd FLOAT NOT NULL,
        output_per_1m_usd FLOAT NOT NULL,
        context_window INT NOT NULL,
        supports_streaming INT NOT NULL
    );
    """,
    """
    IF OBJECT_ID('dbo.service_slos', 'U') IS NULL
    CREATE TABLE dbo.service_slos (
        route NVARCHAR(16) NOT NULL PRIMARY KEY,
        p95_latency_ms_target INT NOT NULL,
        p95_ttft_ms_target INT NOT NULL,
        max_tpot_ms_target FLOAT NOT NULL,
        max_error_rate_pct FLOAT NOT NULL,
        owner_team NVARCHAR(64) NOT NULL
    );
    """,
    """
    IF OBJECT_ID('dbo.daily_cost_budgets', 'U') IS NULL
    CREATE TABLE dbo.daily_cost_budgets (
        dataset_tag NVARCHAR(64) NOT NULL PRIMARY KEY,
        environment NVARCHAR(32) NOT NULL,
        daily_budget_usd FLOAT NOT NULL,
        alert_threshold_pct INT NOT NULL,
        cost_center NVARCHAR(32) NOT NULL
    );
    """,
)

SEED_MODEL_PRICING: list[tuple[Any, ...]] = [
    ("mock-fast", "Mock", "fast", 0.15, 0.60, 128000, 1),
    ("mock-strong", "Mock", "strong", 2.50, 10.00, 128000, 1),
    ("openai/gpt-4o-mini", "OpenAI", "fast", 0.15, 0.60, 128000, 1),
    ("openai/gpt-4o", "OpenAI", "strong", 2.50, 10.00, 128000, 1),
    ("gpt-4o-mini", "OpenAI", "fast", 0.15, 0.60, 128000, 1),
    ("gpt-4o", "OpenAI", "strong", 2.50, 10.00, 128000, 1),
    ("phi-4", "Microsoft", "fast", 0.10, 0.30, 16384, 1),
]

SEED_SERVICE_SLOS: list[tuple[Any, ...]] = [
    ("fast", 500, 180, 12.0, 2.0, "AI Systems Platform"),
    ("strong", 1800, 450, 28.0, 3.0, "AI Systems Platform"),
]

SEED_DAILY_BUDGETS: list[tuple[Any, ...]] = [
    ("smoke_test", "free-track", 0.05, 80, "CC-AZ-FREE"),
    ("live_stream_test", "free-track", 0.05, 80, "CC-AZ-FREE"),
    ("capability_test", "free-track", 0.10, 80, "CC-AZ-FREE"),
    ("capability_stream", "free-track", 0.10, 80, "CC-AZ-FREE"),
    ("ratelimit_test", "free-track", 0.05, 80, "CC-AZ-FREE"),
    ("ratelimit_async", "free-track", 0.05, 80, "CC-AZ-FREE"),
    ("safety_block_test", "free-track", 0.05, 80, "CC-AZ-FREE"),
    ("gsm8k", "eval", 0.25, 80, "CC-AI-EVAL"),
    ("mbpp", "eval", 0.30, 80, "CC-AI-EVAL"),
    ("prod_replay", "staging", 0.50, 75, "CC-AI-SYS"),
]


def load_real_f1_events(jsonl_path: str | Path | None) -> list[GatewayEvent]:
    """Load real Azure F1 GatewayEvent v1 records if the snapshot file exists."""
    if not jsonl_path:
        return []
    path = Path(jsonl_path)
    if not path.is_file():
        return []
    events: list[GatewayEvent] = []
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line:
            continue
        events.append(GatewayEvent.model_validate_json(line))
    return events


def build_deterministic_replay_events() -> list[GatewayEvent]:
    """
    Build a deterministic 60-event benchmark/replay batch covering gsm8k, mbpp,
    prod_replay, fallback routing, safety blocks, timeouts, and streaming TTFT/TPOT.
    Every event is validated through the canonical GatewayEvent v1 Pydantic schema.
    """
    base_ts = datetime(2026, 12, 26, 5, 0, 0, tzinfo=UTC)
    specs: list[dict[str, Any]] = []

    # 20 gsm8k fast/strong benchmark prompts (10 fast ok, 8 strong ok, 2 fallback)
    for i in range(20):
        route = "fast" if i < 10 else "strong"
        model = "gpt-4o-mini" if route == "fast" else "gpt-4o"
        fallback = i in (18, 19)
        in_tok = 90 + i * 7
        out_tok = 110 + (i % 5) * 35
        stream = i % 2 == 0
        ttft = (95 + i * 6) if stream else None
        tpot = round((4.2 if route == "fast" else 11.8) + (i % 4) * 0.6, 3) if stream else None
        lat = int((ttft or 180) + (tpot or 6.0) * out_tok * 0.45)
        specs.append(
            dict(
                idx=i,
                route=route,
                provider="foundry",
                model=model,
                fallback_used=fallback,
                stream=stream,
                prompt_chars=240 + i * 18,
                input_tokens=in_tok,
                output_tokens=out_tok,
                latency_ms=lat,
                ttft_ms=ttft,
                tpot_ms=tpot,
                safety_verdict="allow",
                outcome="ok",
                http_status=200,
                error_code=None,
                dataset_tag="gsm8k",
            )
        )

    # 20 mbpp coding prompts (12 strong, 6 fast, 2 upstream timeouts)
    for j in range(20):
        idx = 20 + j
        is_timeout = j in (18, 19)
        route = "strong" if j < 12 or is_timeout else "fast"
        model = "gpt-4o" if route == "strong" else "phi-4"
        in_tok = 140 + j * 11
        out_tok = 0 if is_timeout else (160 + (j % 4) * 45)
        stream = (not is_timeout) and (j % 3 != 0)
        ttft = (140 + j * 8) if stream else None
        tpot = round((13.5 if route == "strong" else 3.4) + (j % 3) * 0.7, 3) if stream else None
        lat = 30000 if is_timeout else int((ttft or 260) + (tpot or 8.0) * out_tok * 0.4)
        specs.append(
            dict(
                idx=idx,
                route=route,
                provider="foundry",
                model=model,
                fallback_used=j == 11,
                stream=stream,
                prompt_chars=380 + j * 22,
                input_tokens=in_tok,
                output_tokens=out_tok,
                latency_ms=lat,
                ttft_ms=ttft,
                tpot_ms=tpot,
                safety_verdict="allow",
                outcome="timeout" if is_timeout else "ok",
                http_status=504 if is_timeout else 200,
                error_code="upstream_timeout" if is_timeout else None,
                dataset_tag="mbpp",
            )
        )

    # 20 prod_replay prompts (13 ok, 4 safety blocked, 3 rate_limited)
    for k in range(20):
        idx = 40 + k
        route = "fast" if k % 3 != 0 else "strong"
        model = "gpt-4o-mini" if route == "fast" else "gpt-4o"
        if k < 4:
            outcome, verdict, status, err = "blocked", "block", 400, "content_safety_block"
            in_tok, out_tok, lat, stream, ttft, tpot = 0, 0, 42, False, None, None
        elif k < 7:
            outcome, verdict, status, err = "rate_limited", "skipped", 429, "rate_limit_exceeded"
            in_tok, out_tok, lat, stream, ttft, tpot = 0, 0, 2, False, None, None
        else:
            outcome, verdict, status, err = "ok", "allow", 200, None
            in_tok, out_tok = 75 + k * 9, 95 + (k % 5) * 30
            stream = k % 2 == 1
            ttft = (110 + k * 5) if stream else None
            tpot = round((5.1 if route == "fast" else 12.2) + (k % 3) * 0.4, 3) if stream else None
            lat = int((ttft or 190) + (tpot or 6.5) * out_tok * 0.38)
        specs.append(
            dict(
                idx=idx,
                route=route,
                provider="foundry",
                model=model,
                fallback_used=k == 15,
                stream=stream,
                prompt_chars=150 + k * 25,
                input_tokens=in_tok,
                output_tokens=out_tok,
                latency_ms=lat,
                ttft_ms=ttft,
                tpot_ms=tpot,
                safety_verdict=verdict,
                outcome=outcome,
                http_status=status,
                error_code=err,
                dataset_tag="prod_replay",
            )
        )

    events: list[GatewayEvent] = []
    for s in specs:
        i = s["idx"]
        ts = base_ts + timedelta(seconds=i * 45)
        prompt_seed = f"f2-seed-prompt-{i % 48}"  # intentional 12 duplicates for cache-hit SQL queries
        sha = hashlib.sha256(prompt_seed.encode("utf-8")).hexdigest()
        cost = (
            estimate_cost_usd(s["model"], s["input_tokens"], s["output_tokens"])
            if s["outcome"] == "ok"
            else 0.0
        )
        events.append(
            GatewayEvent(
                event_id=f"f2seed_{i:04d}",
                timestamp_utc=ts,
                request_id=f"req_f2seed_{i:04d}",
                route=s["route"],
                provider=s["provider"],
                model=s["model"],
                fallback_used=s["fallback_used"],
                stream=s["stream"],
                prompt_chars=s["prompt_chars"],
                prompt_sha256=sha,
                input_tokens=s["input_tokens"],
                output_tokens=s["output_tokens"],
                latency_ms=s["latency_ms"],
                ttft_ms=s["ttft_ms"],
                tpot_ms=s["tpot_ms"],
                cost_estimate_usd=cost,
                safety_verdict=s["safety_verdict"],
                outcome=s["outcome"],
                http_status=s["http_status"],
                error_code=s["error_code"],
                dataset_tag=s["dataset_tag"],
            )
        )
    return events


def gateway_event_to_row(ev: GatewayEvent) -> tuple[Any, ...]:
    ts = ev.timestamp_utc.isoformat().replace("+00:00", "Z")
    return (
        ev.event_id,
        ev.schema_version,
        ts,
        ev.request_id,
        ev.route,
        ev.provider,
        ev.model,
        1 if ev.fallback_used else 0,
        1 if ev.stream else 0,
        ev.prompt_chars,
        ev.prompt_sha256,
        ev.input_tokens,
        ev.output_tokens,
        ev.latency_ms,
        ev.ttft_ms,
        ev.tpot_ms,
        ev.cost_estimate_usd,
        ev.safety_verdict,
        ev.outcome,
        ev.http_status,
        ev.error_code,
        ev.dataset_tag,
    )


def all_seed_events(jsonl_path: str | Path | None) -> list[GatewayEvent]:
    """Combine live F1 Azure events (deduplicated by event_id) with deterministic replay events."""
    seen: set[str] = set()
    combined: list[GatewayEvent] = []
    for ev in [*load_real_f1_events(jsonl_path), *build_deterministic_replay_events()]:
        if ev.event_id not in seen:
            seen.add(ev.event_id)
            combined.append(ev)
    return combined


def dump_schema_prompt_summary() -> str:
    """Compact DDL-style schema summary for Text-to-SQL prompts and MCP tools."""
    blocks: list[str] = []
    for table_name, meta in TABLE_METADATA.items():
        cols = ", ".join(f"{c[0]} {c[1]}" for c in meta["columns"])
        blocks.append(f"dbo.{table_name}({cols}) -- {meta['description']}")
    return "\n".join(blocks)


def export_events_json_preview(events: list[GatewayEvent], limit: int = 3) -> str:
    return json.dumps([json.loads(e.model_dump_json()) for e in events[:limit]], indent=2)
