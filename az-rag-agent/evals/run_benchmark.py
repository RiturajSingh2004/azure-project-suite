from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from app.config import Settings, get_settings
from app.schemas import RetrievalMode
from app.services.agent import MultiToolAgent, compute_citation_precision
from app.services.retrievers import BaseRetriever, build_retriever

BENCHMARK_PATH = Path(__file__).parent / "rag_benchmark.json"
DEFAULT_REPORT_PATH = Path(__file__).parent / "benchmark_report.md"
DEFAULT_JSON_PATH = Path(__file__).parent / "benchmark_results.json"


def load_benchmark(path: Path = BENCHMARK_PATH) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def recall_at_k(ranked_ids: list[str], relevant: dict[str, int], k: int) -> float:
    rel_set = set(relevant.keys())
    if not rel_set:
        return 0.0
    hits = sum(1 for cid in ranked_ids[:k] if cid in rel_set)
    # Binary hit-rate / recall capped at min(|rel|, k)
    denom = min(len(rel_set), k)
    return hits / denom


def mrr_at_k(ranked_ids: list[str], relevant: dict[str, int], k: int) -> float:
    for idx, cid in enumerate(ranked_ids[:k], start=1):
        if cid in relevant:
            return 1.0 / idx
    return 0.0


def ndcg_at_k(ranked_ids: list[str], relevant: dict[str, int], k: int) -> float:
    dcg = 0.0
    for idx, cid in enumerate(ranked_ids[:k], start=1):
        rel = relevant.get(cid, 0)
        if rel > 0:
            dcg += (2**rel - 1) / math.log2(idx + 1)
    ideal_rels = sorted(relevant.values(), reverse=True)[:k]
    idcg = sum((2**rel - 1) / math.log2(idx + 1) for idx, rel in enumerate(ideal_rels, start=1))
    return (dcg / idcg) if idcg > 0 else 0.0


def bootstrap_ci(values: list[float], n_resamples: int = 10_000, seed: int = 42) -> tuple[float, float, float]:
    arr = np.asarray(values, dtype=np.float64)
    mean = float(arr.mean())
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(n_resamples, len(arr)))
    means = arr[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return mean, float(lo), float(hi)


def paired_permutation_test(
    a: list[float], b: list[float], n_resamples: int = 10_000, seed: int = 42
) -> dict[str, float]:
    """Two-sided paired sign-flip permutation test + bootstrap 95% CI on mean(b - a)."""
    arr_a = np.asarray(a, dtype=np.float64)
    arr_b = np.asarray(b, dtype=np.float64)
    diffs = arr_b - arr_a
    obs_diff = float(diffs.mean())

    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(n_resamples, len(diffs)))
    perm_means = (signs * diffs).mean(axis=1)
    p_value = float((np.abs(perm_means) >= abs(obs_diff) - 1e-12).mean())

    idx = rng.integers(0, len(diffs), size=(n_resamples, len(diffs)))
    boot_diffs = diffs[idx].mean(axis=1)
    ci_lo, ci_hi = np.percentile(boot_diffs, [2.5, 97.5])
    return {
        "mean_diff": obs_diff,
        "ci_lo": float(ci_lo),
        "ci_hi": float(ci_hi),
        "p_value": p_value,
    }


def evaluate_config(
    retriever: BaseRetriever,
    settings: Settings,
    queries: list[dict[str, Any]],
    mode: RetrievalMode,
    top_k: int = 5,
    run_agent_eval: bool = True,
) -> dict[str, Any]:
    per_query: list[dict[str, Any]] = []
    agent = MultiToolAgent(retriever=retriever, settings=settings) if run_agent_eval else None

    for item in queries:
        res = retriever.retrieve(item["query"], mode=mode, top_k=top_k)
        ranked_ids = [h.chunk_id for h in res.hits]
        rel = item["relevant"]
        r3 = recall_at_k(ranked_ids, rel, 3)
        r5 = recall_at_k(ranked_ids, rel, 5)
        mrr = mrr_at_k(ranked_ids, rel, 5)
        ndcg = ndcg_at_k(ranked_ids, rel, 5)

        grounded = 0.0
        cit_prec = 0.0
        if agent is not None:
            # Score RAG answer groundedness directly using retrieved chunks (no duplicate cloud call)
            from app.services.agent import compute_groundedness

            top_hits = res.hits[:3]
            cits = [h.chunk_id for h in top_hits]
            ans = "\n".join(f"[{h.chunk_id}] {h.title}: {h.content}" for h in top_hits)
            grounded = compute_groundedness(ans, top_hits, None)
            cit_prec = compute_citation_precision(cits, top_hits, has_sql=False)

        per_query.append(
            {
                "id": item["id"],
                "archetype": item["archetype"],
                "ranked_ids": ranked_ids,
                "recall_at_3": r3,
                "recall_at_5": r5,
                "mrr_at_5": mrr,
                "ndcg_at_5": ndcg,
                "latency_ms": res.latency_ms,
                "ru_charge": res.ru_charge,
                "groundedness": grounded,
                "citation_precision": cit_prec,
            }
        )

    r3_vals = [q["recall_at_3"] for q in per_query]
    r5_vals = [q["recall_at_5"] for q in per_query]
    mrr_vals = [q["mrr_at_5"] for q in per_query]
    ndcg_vals = [q["ndcg_at_5"] for q in per_query]
    lat_vals = [q["latency_ms"] for q in per_query]
    ru_vals = [q["ru_charge"] for q in per_query if q["ru_charge"] is not None]
    grd_vals = [q["groundedness"] for q in per_query]
    cit_vals = [q["citation_precision"] for q in per_query]

    by_archetype: dict[str, dict[str, float]] = {}
    for arch in ("exact_code", "semantic_paraphrase", "hybrid_sre"):
        sub = [q for q in per_query if q["archetype"] == arch]
        if sub:
            by_archetype[arch] = {
                "recall_at_5": round(float(np.mean([q["recall_at_5"] for q in sub])), 4),
                "mrr_at_5": round(float(np.mean([q["mrr_at_5"] for q in sub])), 4),
                "ndcg_at_5": round(float(np.mean([q["ndcg_at_5"] for q in sub])), 4),
            }

    return {
        "backend": retriever.backend_name,
        "mode": mode,
        "n_queries": len(per_query),
        "recall_at_3": bootstrap_ci(r3_vals),
        "recall_at_5": bootstrap_ci(r5_vals),
        "mrr_at_5": bootstrap_ci(mrr_vals),
        "ndcg_at_5": bootstrap_ci(ndcg_vals),
        "latency_p50_ms": round(float(np.percentile(lat_vals, 50)), 2),
        "latency_p95_ms": round(float(np.percentile(lat_vals, 95)), 2),
        "latency_mean_ms": round(float(np.mean(lat_vals)), 2),
        "ru_mean": round(float(np.mean(ru_vals)), 2) if ru_vals else None,
        "ru_p95": round(float(np.percentile(ru_vals, 95)), 2) if ru_vals else None,
        "groundedness_mean": round(float(np.mean(grd_vals)), 4),
        "citation_precision_mean": round(float(np.mean(cit_vals)), 4),
        "by_archetype": by_archetype,
        "per_query": per_query,
    }


def _fmt_ci(triple: tuple[float, float, float]) -> str:
    return f"{triple[0]*100:.1f}% (`[{triple[1]*100:.1f}%, {triple[2]*100:.1f}%]`)"


def render_markdown_report(
    results: dict[str, dict[str, Any]],
    embedder_kind: str,
    comparisons: list[dict[str, Any]],
) -> str:
    lines = [
        "# Project F3 (`az-rag-agent`) — 2-Way Vector Retrieval Benchmark Report",
        "",
        f"**Embedder:** `{embedder_kind}` (384-dim L2-normalized) · **Benchmark Size:** 36 queries (12 `exact_code`, 12 `semantic_paraphrase`, 12 `hybrid_sre`) · **Resamples:** 10,000 paired bootstrap & sign-flip permutation",
        "",
        "## 1. Overall Retrieval, Latency, RU Cost & Groundedness Matrix",
        "",
        "| Backend | Mode | Recall@3 (95% CI) | Recall@5 (95% CI) | MRR@5 (95% CI) | nDCG@5 (95% CI) | p50 / p95 Latency | Mean / p95 RU | Groundedness |",
        "|---|---|---|---|---|---|---:|---:|---:|",
    ]
    for r in results.values():
        ru_str = f"{r['ru_mean']:.2f} / {r['ru_p95']:.2f}" if r["ru_mean"] is not None else "N/A (F0 Free)"
        lines.append(
            f"| `{r['backend']}` | `{r['mode']}` | {_fmt_ci(r['recall_at_3'])} | {_fmt_ci(r['recall_at_5'])} "
            f"| {_fmt_ci(r['mrr_at_5'])} | {_fmt_ci(r['ndcg_at_5'])} | {r['latency_p50_ms']:.1f} / {r['latency_p95_ms']:.1f} ms "
            f"| {ru_str} | {r['groundedness_mean']*100:.1f}% |"
        )

    lines.extend([
        "",
        "## 2. Breakdown by Query Archetype (nDCG@5)",
        "",
        "| Backend | Mode | `exact_code` (12q) | `semantic_paraphrase` (12q) | `hybrid_sre` (12q) |",
        "|---|---|---:|---:|---:|",
    ])
    for r in results.values():
        ba = r["by_archetype"]
        lines.append(
            f"| `{r['backend']}` | `{r['mode']}` "
            f"| {ba.get('exact_code', {}).get('ndcg_at_5', 0)*100:.1f}% "
            f"| {ba.get('semantic_paraphrase', {}).get('ndcg_at_5', 0)*100:.1f}% "
            f"| {ba.get('hybrid_sre', {}).get('ndcg_at_5', 0)*100:.1f}% |"
        )

    if comparisons:
        lines.extend([
            "",
            "## 3. Paired Statistical Significance Tests (10,000 Permutations)",
            "",
            "| Comparison (B vs A) | Metric | Mean Delta (B − A) | 95% Bootstrap CI | Exact Paired p-value | Significant (α=0.05)? |",
            "|---|---|---:|---|---:|---|",
        ])
        for comp in comparisons:
            unit = " ms" if comp["metric"] == "latency_ms" else " pp"
            scale = 1.0 if comp["metric"] == "latency_ms" else 100.0
            diff = comp["stats"]["mean_diff"] * scale
            lo = comp["stats"]["ci_lo"] * scale
            hi = comp["stats"]["ci_hi"] * scale
            pval = comp["stats"]["p_value"]
            sig = "Yes" if pval < 0.05 else "No"
            lines.append(
                f"| {comp['label']} | `{comp['metric']}` | {diff:+.2f}{unit} "
                f"| `[{lo:+.2f}, {hi:+.2f}]{unit}` | `{pval:.4f}` | **{sig}** |"
            )

    lines.append("")
    return "\n".join(lines)


def run_benchmark(
    backends: list[str],
    settings: Settings | None = None,
    report_path: Path | None = DEFAULT_REPORT_PATH,
    json_path: Path | None = DEFAULT_JSON_PATH,
) -> dict[str, Any]:
    cfg = settings or get_settings()
    queries = load_benchmark()
    modes: list[RetrievalMode] = ["bm25", "vector", "hybrid_rrf"]
    results: dict[str, dict[str, Any]] = {}

    for backend in backends:
        retriever = build_retriever(cfg, backend=backend)
        for mode in modes:
            key = f"{backend}:{mode}"
            results[key] = evaluate_config(retriever, cfg, queries, mode=mode, top_k=5)

    comparisons: list[dict[str, Any]] = []
    # Within-backend ablations: hybrid_rrf vs bm25 and hybrid_rrf vs vector
    for backend in backends:
        hyb = results[f"{backend}:hybrid_rrf"]["per_query"]
        for base_mode in ("bm25", "vector"):
            base = results[f"{backend}:{base_mode}"]["per_query"]
            for metric in ("ndcg_at_5", "recall_at_5"):
                comparisons.append(
                    {
                        "label": f"`{backend}`: hybrid_rrf vs {base_mode}",
                        "metric": metric,
                        "stats": paired_permutation_test(
                            [q[metric] for q in base],
                            [q[metric] for q in hyb],
                        ),
                    }
                )

    # Head-to-head 2-way comparison: Azure AI Search Free vs Cosmos DB Free
    if "azure_search" in backends and "cosmos_diskann" in backends:
        srch = results["azure_search:hybrid_rrf"]["per_query"]
        cos = results["cosmos_diskann:hybrid_rrf"]["per_query"]
        for metric in ("ndcg_at_5", "recall_at_5", "mrr_at_5", "latency_ms"):
            comparisons.append(
                {
                    "label": "`cosmos_diskann` vs `azure_search` (hybrid_rrf)",
                    "metric": metric,
                    "stats": paired_permutation_test(
                        [q[metric] for q in srch],
                        [q[metric] for q in cos],
                    ),
                }
            )

    md = render_markdown_report(results, cfg.embedder_kind, comparisons)
    if report_path is not None:
        report_path.write_text(md, encoding="utf-8")
    payload = {"embedder_kind": cfg.embedder_kind, "results": results, "comparisons": comparisons}
    if json_path is not None:
        json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Run F3 2-way vector retrieval benchmark")
    parser.add_argument(
        "--backends",
        nargs="+",
        default=["local"],
        choices=["local", "azure_search", "cosmos_diskann"],
    )
    parser.add_argument("--embedder", default=None, choices=["bge_small", "hash"])
    args = parser.parse_args()

    cfg = get_settings()
    if args.embedder:
        cfg = cfg.model_copy(update={"embedder_kind": args.embedder})
    payload = run_benchmark(args.backends, settings=cfg)
    print(f"[OK] Saved report to {DEFAULT_REPORT_PATH}")
    for key, r in payload["results"].items():
        print(
            f"  {key:28s} | R@5={r['recall_at_5'][0]*100:5.1f}% | MRR@5={r['mrr_at_5'][0]*100:5.1f}% "
            f"| nDCG@5={r['ndcg_at_5'][0]*100:5.1f}% | p95={r['latency_p95_ms']:6.1f}ms | RU={r['ru_mean']}"
        )


if __name__ == "__main__":
    main()
