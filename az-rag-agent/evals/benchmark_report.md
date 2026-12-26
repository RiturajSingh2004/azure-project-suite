# Project F3 (`az-rag-agent`) — 2-Way Vector Retrieval Benchmark Report

**Embedder:** `bge_small` (384-dim L2-normalized) · **Benchmark Size:** 36 queries (12 `exact_code`, 12 `semantic_paraphrase`, 12 `hybrid_sre`) · **Resamples:** 10,000 paired bootstrap & sign-flip permutation

## 1. Overall Retrieval, Latency, RU Cost & Groundedness Matrix

| Backend | Mode | Recall@3 (95% CI) | Recall@5 (95% CI) | MRR@5 (95% CI) | nDCG@5 (95% CI) | p50 / p95 Latency | Mean / p95 RU | Groundedness |
|---|---|---|---|---|---|---:|---:|---:|
| `azure_search` | `bm25` | 71.3% (`[63.4%, 79.2%]`) | 79.2% (`[70.8%, 87.5%]`) | 98.6% (`[95.8%, 100.0%]`) | 90.4% (`[87.6%, 93.1%]`) | 250.3 / 290.9 ms | N/A (F0 Free) | 100.0% |
| `azure_search` | `vector` | 68.1% (`[59.7%, 76.4%]`) | 79.2% (`[69.4%, 87.5%]`) | 95.8% (`[88.9%, 100.0%]`) | 88.5% (`[81.7%, 93.3%]`) | 262.9 / 279.2 ms | N/A (F0 Free) | 100.0% |
| `azure_search` | `hybrid_rrf` | 73.6% (`[65.3%, 81.9%]`) | 83.3% (`[75.0%, 90.3%]`) | 98.1% (`[94.4%, 100.0%]`) | 91.3% (`[87.3%, 94.4%]`) | 268.1 / 281.1 ms | N/A (F0 Free) | 100.0% |
| `cosmos_diskann` | `bm25` | 69.4% (`[59.7%, 79.2%]`) | 78.7% (`[70.4%, 87.0%]`) | 94.0% (`[86.3%, 100.0%]`) | 85.3% (`[78.5%, 91.2%]`) | 1940.8 / 2078.4 ms | 19.89 / 20.18 | 100.0% |
| `cosmos_diskann` | `vector` | 68.1% (`[59.7%, 76.4%]`) | 79.2% (`[69.4%, 87.5%]`) | 95.8% (`[88.9%, 100.0%]`) | 88.5% (`[81.7%, 93.3%]`) | 979.4 / 985.5 ms | 4.59 / 4.59 | 100.0% |
| `cosmos_diskann` | `hybrid_rrf` | 71.3% (`[63.4%, 79.2%]`) | 79.2% (`[70.8%, 87.5%]`) | 98.1% (`[94.4%, 100.0%]`) | 89.8% (`[85.7%, 93.1%]`) | 2438.4 / 2674.2 ms | 20.86 / 21.15 | 100.0% |

## 2. Breakdown by Query Archetype (nDCG@5)

| Backend | Mode | `exact_code` (12q) | `semantic_paraphrase` (12q) | `hybrid_sre` (12q) |
|---|---|---:|---:|---:|
| `azure_search` | `bm25` | 92.0% | 85.0% | 94.3% |
| `azure_search` | `vector` | 92.6% | 77.5% | 95.3% |
| `azure_search` | `hybrid_rrf` | 91.1% | 85.7% | 96.9% |
| `cosmos_diskann` | `bm25` | 94.2% | 76.6% | 85.0% |
| `cosmos_diskann` | `vector` | 92.6% | 77.5% | 95.3% |
| `cosmos_diskann` | `hybrid_rrf` | 91.5% | 84.0% | 93.8% |

## 3. Paired Statistical Significance Tests (10,000 Permutations)

| Comparison (B vs A) | Metric | Mean Delta (B − A) | 95% Bootstrap CI | Exact Paired p-value | Significant (α=0.05)? |
|---|---|---:|---|---:|---|
| `azure_search`: hybrid_rrf vs bm25 | `ndcg_at_5` | +0.83 pp | `[-2.82, +4.21] pp` | `0.6606` | **No** |
| `azure_search`: hybrid_rrf vs bm25 | `recall_at_5` | +4.17 pp | `[-2.78, +11.11] pp` | `0.4541` | **No** |
| `azure_search`: hybrid_rrf vs vector | `ndcg_at_5` | +2.78 pp | `[-0.28, +6.56] pp` | `0.1461` | **No** |
| `azure_search`: hybrid_rrf vs vector | `recall_at_5` | +4.17 pp | `[-2.78, +11.11] pp` | `0.4509` | **No** |
| `cosmos_diskann`: hybrid_rrf vs bm25 | `ndcg_at_5` | +4.51 pp | `[-0.14, +10.25] pp` | `0.1045` | **No** |
| `cosmos_diskann`: hybrid_rrf vs bm25 | `recall_at_5` | +0.46 pp | `[-5.56, +6.48] pp` | `1.0000` | **No** |
| `cosmos_diskann`: hybrid_rrf vs vector | `ndcg_at_5` | +1.31 pp | `[-2.33, +5.59] pp` | `0.5406` | **No** |
| `cosmos_diskann`: hybrid_rrf vs vector | `recall_at_5` | +0.00 pp | `[-8.33, +8.33] pp` | `1.0000` | **No** |
| `cosmos_diskann` vs `azure_search` (hybrid_rrf) | `ndcg_at_5` | -1.47 pp | `[-3.45, +0.33] pp` | `0.1493` | **No** |
| `cosmos_diskann` vs `azure_search` (hybrid_rrf) | `recall_at_5` | -4.17 pp | `[-11.11, +1.39] pp` | `0.3768` | **No** |
| `cosmos_diskann` vs `azure_search` (hybrid_rrf) | `mrr_at_5` | +0.00 pp | `[+0.00, +0.00] pp` | `1.0000` | **No** |
| `cosmos_diskann` vs `azure_search` (hybrid_rrf) | `latency_ms` | +2190.71 ms | `[+2172.56, +2213.79] ms` | `0.0000` | **Yes** |
