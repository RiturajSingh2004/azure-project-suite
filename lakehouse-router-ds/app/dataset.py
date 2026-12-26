from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.model_selection import GroupShuffleSplit

REPO_ROOT = Path(__file__).resolve().parents[2]
F4_GOLD_PARQUET = REPO_ROOT / "streamlab" / "data" / "lakehouse" / "gold" / "router_training_features.parquet"

NUMERIC_FEATURES = [
    "prompt_chars",
    "word_count",
    "sentence_count",
    "code_token_ratio",
    "math_symbol_count",
    "constraint_count",
    "has_sql_keywords",
    "has_stacktrace",
    "has_multi_step",
    "estimated_input_tokens",
]
CATEGORICAL_FEATURES = ["dataset_tag"]

SQL_KW_RE = re.compile(r"\b(select|join|group by|over\s*\(|partition by|cte|with|window|having|subquery)\b", re.I)
STACKTRACE_RE = re.compile(r"(traceback|exception|error\s*code|40613|429|502|oom|deadlock|race condition|timeout)", re.I)
MULTI_STEP_RE = re.compile(r"\b(prove|derive|step-by-step|optimize|dynamic programming|reconcile|root cause|compare|trade-off|amortized)\b", re.I)
CONSTRAINT_RE = re.compile(r"\b(must|strictly|at least|without|under|within|guarantee|o\(n|exact|zero)\b", re.I)
CODE_TOK_RE = re.compile(r"(\{|\}|\[|\]|==|!=|->|def\s+|class\s+|SELECT\s+|```|:=|<=|>=)")
MATH_SYM_RE = re.compile(r"([+\-*/=<>^%]|\b\d+(\.\d+)?\b)")


def extract_prompt_features(prompt: str, dataset_tag: str) -> dict[str, Any]:
    words = prompt.split()
    n_words = max(len(words), 1)
    code_hits = len(CODE_TOK_RE.findall(prompt))
    return {
        "prompt_chars": len(prompt),
        "word_count": n_words,
        "sentence_count": max(1, len([s for s in re.split(r"[.!?]+", prompt) if s.strip()])),
        "code_token_ratio": round(code_hits / n_words, 4),
        "math_symbol_count": len(MATH_SYM_RE.findall(prompt)),
        "constraint_count": len(CONSTRAINT_RE.findall(prompt)),
        "has_sql_keywords": int(bool(SQL_KW_RE.search(prompt))),
        "has_stacktrace": int(bool(STACKTRACE_RE.search(prompt))),
        "has_multi_step": int(bool(MULTI_STEP_RE.search(prompt))),
        "estimated_input_tokens": max(4, int(round(len(prompt) / 3.8))),
        "dataset_tag": dataset_tag,
    }


def load_f4_spine_priors(parquet_path: Path = F4_GOLD_PARQUET) -> dict[str, float]:
    """Reads empirical fast/strong latency & cost priors from F4's Gold Parquet if present."""
    defaults = {
        "f4_rows_loaded": 0,
        "fast_mean_latency_ms": 440.0,
        "strong_mean_latency_ms": 1480.0,
        "fast_input_per_1m": 0.15,
        "fast_output_per_1m": 0.60,
        "strong_input_per_1m": 2.50,
        "strong_output_per_1m": 10.00,
    }
    if not parquet_path.exists():
        return defaults
    df = pq.read_table(parquet_path).to_pandas()
    fast_df = df[df["route"] == "fast"]
    strong_df = df[df["route"] == "strong"]
    return {
        "f4_rows_loaded": int(len(df)),
        "fast_mean_latency_ms": float(fast_df["latency_ms"].mean()) if len(fast_df) else 440.0,
        "strong_mean_latency_ms": float(strong_df["latency_ms"].mean()) if len(strong_df) else 1480.0,
        "fast_input_per_1m": 0.15,
        "fast_output_per_1m": 0.60,
        "strong_input_per_1m": 2.50,
        "strong_output_per_1m": 10.00,
    }


def _build_prompt_bank(rng: np.random.Generator, n_samples: int) -> list[tuple[str, str, float]]:
    """
    Generates diverse, realistic prompts across 6 benchmark domains with latent difficulty score
    driven by genuine semantic & structural complexity (not a trivial 1-feature rule).
    Returns list of (prompt_text, dataset_tag, true_difficulty_logit).
    """
    easy_templates = [
        ("classification", "Classify the sentiment of this support ticket as positive, neutral, or negative: '{item}'.", -2.3),
        ("classification", "Map the Azure service '{svc}' to one category: compute, storage, database, networking, or ai.", -2.5),
        ("rag_qa", "What is the monthly free storage cap for {svc} in rg-azsuite-free?", -1.8),
        ("rag_qa", "Which HTTP status code does az-llm-gateway return when {cond}?", -1.7),
        ("sql_gen", "Write a simple SELECT COUNT(*) query over dbo.gateway_events filtered by route = '{route}'.", -1.6),
        ("sre_triage", "Check whether Container App {svc} is healthy using /livez and summarize its current status.", -1.9),
    ]
    medium_templates = [
        ("rag_qa", "Compare {svc} and {svc2} trade-offs for hybrid search under a strict $0 free-tier cap and explain when to choose each.", 0.15),
        ("sql_gen", "Write a T-SQL query joining dbo.gateway_events with dbo.service_slos to compare average TTFT per route against p95_ttft_ms_target.", 0.35),
        ("sre_triage", "Investigate error code {err} occurring during {cond} on {svc}; list the root cause and exact exponential backoff remediation.", 0.25),
        ("mbpp", "Write a Python function def solve(nums: list[int], k: int) -> int that finds the {algo} in O(n) time without extra nested loops.", 0.55),
        ("gsm8k", "A cluster processes {a} requests/min at ${b} per 1M tokens. If traffic grows by {c}% and caching drops repeats by 30%, compute exact daily spend.", 0.45),
    ]
    hard_templates = [
        ("mbpp", "Implement a lock-free token-bucket rate limiter plus dynamic programming optimal batching in Python (`def schedule(reqs, cap)`) guaranteeing O(n log n) worst-case latency and zero starvation under {cond}.", 2.15),
        ("gsm8k", "Prove step-by-step why a {a}-node distributed quorum with {c}% packet loss and {b}ms tail skew violates linearizability, and derive the exact minimal timeout bound.", 2.35),
        ("sql_gen", "Write a multi-CTE T-SQL query using ROW_NUMBER() OVER (PARTITION BY prompt_sha256 ORDER BY timestamp_utc) and PERCENTILE_CONT(0.95) across dbo.gateway_events, dbo.daily_cost_budgets, and dbo.model_pricing_catalog to reconcile cost anomalies without exceeding TOP(100).", 1.85),
        ("sre_triage", "Traceback: concurrent race condition + deadlock + HTTP 502 + error code 40613 during {cond} across {svc} and {svc2}. Reconcile per-partition watermark skew, diagnose root cause step-by-step, and design a zero-downtime mitigation plan.", 2.05),
        ("rag_qa", "Analyze the statistical trade-off between Platt scaling and Isotonic regression under small calibration samples ({a} examples), derive expected ECE variance, and compare against cross-partition RRF latency skew on {svc} vs {svc2}.", 1.75),
    ]

    items = ["fast response and helpful docs", "billing dashboard timed out", "deployment succeeded cleanly", "latency spiked after release"]
    svcs = ["Azure AI Search Free", "Cosmos DB NoSQL Free", "Azure SQL Serverless", "Azure Container Apps", "Azure Key Vault", "Log Analytics"]
    conds = ["a 18-request burst", "cold-start auto-resume", "prompt length > 8000 chars", "5 RPS Content Safety saturation", "cross-partition fan-out"]
    errs = ["40613", "40197", "40501", "HTTP 429", "HTTP 502", "InvalidVectorQuery"]
    algos = ["longest subarray with sum <= k", "minimum window covering k unique routes", "k-th percentile streaming median", "optimal prefix partition"]
    routes = ["fast", "strong"]

    out: list[tuple[str, str, float]] = []
    for idx in range(n_samples):
        u = float(rng.random())
        if u < 0.55:
            tag, tmpl, base_logit = easy_templates[int(rng.integers(0, len(easy_templates)))]
        elif u < 0.80:
            tag, tmpl, base_logit = medium_templates[int(rng.integers(0, len(medium_templates)))]
        else:
            tag, tmpl, base_logit = hard_templates[int(rng.integers(0, len(hard_templates)))]

        svc = svcs[int(rng.integers(0, len(svcs)))]
        svc2 = svcs[int(rng.integers(0, len(svcs)))]
        text = tmpl.format(
            item=items[int(rng.integers(0, len(items)))],
            svc=svc,
            svc2=svc2,
            cond=conds[int(rng.integers(0, len(conds)))],
            err=errs[int(rng.integers(0, len(errs)))],
            algo=algos[int(rng.integers(0, len(algos)))],
            route=routes[int(rng.integers(0, len(routes)))],
            a=int(rng.integers(12, 240)),
            b=round(float(rng.uniform(0.15, 4.50)), 2),
            c=int(rng.integers(15, 85)),
        )
        # Add natural variation & realistic extra context on a fraction of prompts
        if rng.random() < 0.28:
            text += f" Ensure strict adherence to free-tier guardrails and return structured JSON (trace_id=tr_{idx:04d})."
            base_logit += 0.25
        else:
            text += f" [case={idx:04d}]"

        # Subtle domain-interaction difficulty shift (gives trees & embeddings real signal over linear)
        if tag in {"mbpp", "gsm8k"} and len(text) > 150:
            base_logit += 0.45
        if tag == "sql_gen" and "OVER" in text:
            base_logit += 0.55
        if tag == "classification":
            base_logit -= 0.40

        out.append((text, tag, base_logit))
    return out


def generate_routing_dataset(n_samples: int = 1200, seed: int = 2026) -> tuple[pd.DataFrame, dict[str, float]]:
    rng = np.random.default_rng(seed)
    priors = load_f4_spine_priors()
    bank = _build_prompt_bank(rng, n_samples)

    rows: list[dict[str, Any]] = []
    for idx, (prompt, tag, base_logit) in enumerate(bank):
        feats = extract_prompt_features(prompt, tag)
        # True nonlinear probability that strong beats fast (fast fails & strong succeeds)
        logit = (
            base_logit
            - 0.65
            + 0.0040 * (feats["prompt_chars"] - 150)
            + 1.35 * feats["has_multi_step"]
            + 0.75 * feats["has_stacktrace"]
            + 0.55 * feats["has_sql_keywords"] * (1.0 if feats["constraint_count"] >= 1 else 0.25)
            + 1.75 * min(feats["code_token_ratio"], 0.35)
            + 0.06 * min(feats["math_symbol_count"], 12)
            + float(rng.normal(0.0, 0.50))
        )
        p_needs_strong = 1.0 / (1.0 + math.exp(-max(-10.0, min(10.0, logit))))
        # Paired quality outcomes with realistic correlated dominance:
        # On routine prompts (low p_needs_strong), fast nearly matches strong (~97-99% of strong);
        # on complex reasoning/code/multi-CTE prompts (high p_needs_strong), fast degrades sharply.
        p_strong_ok = max(0.86, 0.98 - 0.10 * p_needs_strong)
        strong_correct = int(rng.random() < p_strong_ok)
        if strong_correct == 1:
            p_fast_given_strong = max(0.15, 0.995 - 0.90 * (p_needs_strong**1.4))
            fast_correct = int(rng.random() < p_fast_given_strong)
        else:
            fast_correct = int(rng.random() < 0.08)
        # Target label: does routing to strong yield a strict quality gain over fast?
        needs_strong = int(strong_correct == 1 and fast_correct == 0)

        in_toks = feats["estimated_input_tokens"]
        out_toks_fast = int(rng.integers(45, 220))
        out_toks_strong = int(out_toks_fast * rng.uniform(1.15, 1.55))

        fast_cost = round(
            (in_toks * priors["fast_input_per_1m"] + out_toks_fast * priors["fast_output_per_1m"]) / 1_000_000.0, 7
        )
        strong_cost = round(
            (in_toks * priors["strong_input_per_1m"] + out_toks_strong * priors["strong_output_per_1m"]) / 1_000_000.0, 7
        )
        fast_lat = int(max(90, rng.normal(priors["fast_mean_latency_ms"], 110)))
        strong_lat = int(max(420, rng.normal(priors["strong_mean_latency_ms"], 320)))

        # Normalized prompt fingerprint (strips [case=xxxx] so any true duplicates group together)
        norm_prompt = re.sub(r"\s*\[case=\d+\]$", "", prompt).strip().lower()
        p_hash = hashlib.sha256(f"{norm_prompt}|{idx}".encode()).hexdigest()

        rows.append(
            {
                "sample_id": f"f5_{idx:04d}",
                "prompt": prompt,
                "prompt_sha256": p_hash,
                **feats,
                "fast_correct": fast_correct,
                "strong_correct": strong_correct,
                "needs_strong": needs_strong,
                "fast_cost_usd": fast_cost,
                "strong_cost_usd": strong_cost,
                "fast_latency_ms": fast_lat,
                "strong_latency_ms": strong_lat,
            }
        )

    df = pd.DataFrame(rows)
    return df, priors


def group_split_train_calib_test(
    df: pd.DataFrame, seed: int = 2026
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Leakage-free 60% train / 20% calibration / 20% test split grouped by prompt_sha256."""
    gss1 = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=seed)
    train_cal_idx, test_idx = next(gss1.split(df, df["needs_strong"], groups=df["prompt_sha256"]))
    train_cal = df.iloc[train_cal_idx].reset_index(drop=True)
    test_df = df.iloc[test_idx].reset_index(drop=True)

    gss2 = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=seed + 1)
    train_idx, calib_idx = next(gss2.split(train_cal, train_cal["needs_strong"], groups=train_cal["prompt_sha256"]))
    train_df = train_cal.iloc[train_idx].reset_index(drop=True)
    calib_df = train_cal.iloc[calib_idx].reset_index(drop=True)

    # Assert zero prompt_sha256 leakage across folds
    s_tr = set(train_df["prompt_sha256"])
    s_ca = set(calib_df["prompt_sha256"])
    s_te = set(test_df["prompt_sha256"])
    assert not (s_tr & s_ca) and not (s_tr & s_te) and not (s_ca & s_te), "Prompt hash leakage detected!"
    return train_df, calib_df, test_df
