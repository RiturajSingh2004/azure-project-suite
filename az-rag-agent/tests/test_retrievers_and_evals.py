from __future__ import annotations

from app.config import Settings
from app.services.corpus import get_corpus_chunks
from app.services.embeddings import HashEmbedder
from app.services.retrievers import LocalDualRetriever
from evals.run_benchmark import (
    load_benchmark,
    mrr_at_k,
    ndcg_at_k,
    paired_permutation_test,
    recall_at_k,
    run_benchmark,
)


def test_corpus_integrity_and_categories() -> None:
    chunks = get_corpus_chunks()
    assert len(chunks) == 48
    ids = [c.chunk_id for c in chunks]
    assert len(set(ids)) == 48
    cats = {c.category for c in chunks}
    assert cats == {
        "gateway_sre",
        "finops_routing",
        "sql_security",
        "azure_search_rag",
        "cosmos_diskann",
        "platform_observability",
    }


def test_local_dual_retriever_modes_and_category_filter() -> None:
    retriever = LocalDualRetriever(HashEmbedder())
    for mode in ("vector", "bm25", "hybrid_rrf"):
        res = retriever.retrieve("Azure SQL 40613 40197 40501 exponential backoff", mode=mode, top_k=5)
        assert res.backend == "local"
        assert res.mode == mode
        assert len(res.hits) == 5
        assert res.hits[0].chunk_id == "sql-05"

    filtered = retriever.retrieve("vector index", mode="hybrid_rrf", top_k=5, category_filter="cosmos_diskann")
    assert len(filtered.hits) == 5
    assert all(h.category == "cosmos_diskann" for h in filtered.hits)


def test_ir_metrics_and_permutation_test() -> None:
    rel = {"a": 2, "b": 1}
    assert recall_at_k(["a", "c", "b"], rel, 3) == 1.0
    assert mrr_at_k(["x", "b", "a"], rel, 3) == 0.5
    assert ndcg_at_k(["a", "b"], rel, 2) == 1.0
    assert ndcg_at_k(["x", "y"], rel, 2) == 0.0

    # Strongly positive shift should yield p < 0.01
    a = [0.2] * 16
    b = [0.9] * 16
    stats = paired_permutation_test(a, b, n_resamples=2000)
    assert stats["mean_diff"] > 0.65
    assert stats["p_value"] < 0.01


def test_benchmark_harness_runs_end_to_end_offline() -> None:
    queries = load_benchmark()
    assert len(queries) == 36
    cfg = Settings(rag_backend="local", embedder_kind="hash")
    payload = run_benchmark(["local"], settings=cfg, report_path=None, json_path=None)
    hyb = payload["results"]["local:hybrid_rrf"]
    assert hyb["n_queries"] == 36
    assert hyb["recall_at_5"][0] >= 0.70
    assert hyb["groundedness_mean"] >= 0.90
    assert hyb["citation_precision_mean"] == 1.0
