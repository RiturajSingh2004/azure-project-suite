# Project F5 (`lakehouse-router-ds`) — Calibrated LLM Router Evaluation Report

**Dataset:** `1200` prompts (`train=720`, `calib=240`, `test=240`, zero `prompt_sha256` leakage) · **F4 Gold Spine Priors:** `556` rows · **Embedder:** `bge_small` · **Positive Rate (`needs_strong`):** `35.2%`

## 1. Model & Post-Hoc Calibration Comparison (Held-Out Test Fold)

| Model Family | Variant | ROC-AUC | PR-AUC | Brier Score (lower=better) | ECE 10-bin (lower=better) |
|---|---|---:|---:|---:|---:|
| `logreg` | `raw` | `0.8363` | `0.6835` | `0.1571` | `0.0594` |
| `logreg` | `platt` *(best)* | `0.8363` | `0.6835` | `0.1566` | `0.0715` |
| `logreg` | `isotonic` | `0.8236` | `0.6516` | `0.1628` | `0.0620` |
| `lightgbm` | `raw` | `0.8287` | `0.6985` | `0.1627` | `0.0740` |
| `lightgbm` | `platt` *(best)* | `0.8287` | `0.6985` | `0.1589` | `0.0388` |
| `lightgbm` | `isotonic` | `0.8156` | `0.6592` | `0.1641` | `0.0510` |
| `embedding_mlp` | `raw` | `0.8357` | `0.7191` | `0.1576` | `0.0590` |
| `embedding_mlp` | `platt` *(best)* | `0.8357` | `0.7191` | `0.1555` | `0.0459` |
| `embedding_mlp` | `isotonic` | `0.8267` | `0.6585` | `0.1615` | `0.0570` |

## 2. Cost-Quality Pareto Sweet-Spot Operating Points (>=95% Quality Retention)

| Router Policy | Threshold (tau) | Realized Quality | Quality Retention | Cost / 1k Reqs | Savings vs Strong | Strong Share | Mean Latency |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Always-Fast (gpt-4o-mini)` | `1.00` | `56.2%` | `60.5%` | `$0.0869` | `95.5%` | `0.0%` | — |
| `Always-Strong (gpt-4o)` | `0.00` | `92.9%` | `100.0%` | `$1.9134` | `0.0%` | `100.0%` | — |
| `logreg` (`platt`) | `0.45` | `88.8%` | `95.5%` | `$1.0919` | **`-42.9%`** | `52.9%` | `899 ms` |
| `lightgbm` (`platt`) | `0.46` | `88.3%` | `95.1%` | `$1.0634` | **`-44.4%`** | `51.2%` | `882 ms` |
| `embedding_mlp` (`platt`) | `0.53` | `88.3%` | `95.1%` | `$1.0608` | **`-44.6%`** | `50.8%` | `869 ms` |

## 3. Paired Statistical Significance Tests on Brier Score (10,000 Permutations)

| Comparison (B vs A) | Mean Brier Diff (B − A) | 95% Bootstrap CI | Exact Paired p-value |
|---|---:|---|---:|
| `lightgbm_vs_logreg_brier` | `+0.0023` | `[-0.0093, +0.0140]` | `0.6953` |
| `embedding_mlp_vs_logreg_brier` | `-0.0011` | `[-0.0080, +0.0059]` | `0.7587` |
| `embedding_mlp_vs_lightgbm_brier` | `-0.0034` | `[-0.0131, +0.0061]` | `0.4926` |

## 4. Top LightGBM Global SHAP Feature Attributions

| Rank | Feature | Mean `|SHAP|` |
|---:|---|---:|
| 1 | `constraint_count` | `1.2732` |
| 2 | `prompt_chars` | `0.4906` |
| 3 | `sentence_count` | `0.4054` |
| 4 | `code_token_ratio` | `0.3783` |
| 5 | `word_count` | `0.2914` |
| 6 | `has_stacktrace` | `0.1538` |
| 7 | `math_symbol_count` | `0.1393` |
| 8 | `has_multi_step` | `0.1312` |
