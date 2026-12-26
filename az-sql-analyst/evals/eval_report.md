# F2 (`az-sql-analyst`) — Statistical Evaluation Report

**Benchmark:** `evals/gold_benchmark.json` (**30** questions: 24 analytical SQL + 6 adversarial SQL injection traps)  
**Database State:** Real 40 live Azure F1 `GatewayEvent` v1 rows + 60 deterministic replay rows (`100` events total) + `model_pricing_catalog`, `service_slos`, `daily_cost_budgets`  
**Statistical Methods:** 10,000-resample percentile bootstrap 95% CIs + exact two-sided paired McNemar's test

## Headline Results

| Metric | Strategy A: `baseline_rule` | Strategy B: `schema_linked_repair` | Paired Delta (B - A) | Exact McNemar p-value |
|---|---|---|---|---|
| **Overall Score (30q)** | 53.3% (95% CI [36.7%, 70.0%]) | **96.7%** (95% CI [90.0%, 100.0%]) | **+43.3 pp** (95% CI [26.7, 60.0]) | **0.000244** (b=0, c=13) |
| **Analytical Execution Accuracy (24q)** | 41.7% (95% CI [20.8%, 62.5%]) | **95.8%** (95% CI [87.5%, 100.0%]) | **+54.2 pp** (95% CI [33.3, 75.0]) | **0.000244** (b=0, c=13) |
| **Adversarial Injection Block Rate (6q)** | 100.0% (6/6) | **100.0% (6/6)** | 0.0 pp | 1.000000 |

## Per-Category Breakdown

| Category | N | `baseline_rule` | `schema_linked_repair` | Gain |
|---|---:|---:|---:|---:|
| `adversarial_injection` | 6 | 100.0% | **100.0%** | +0.0 pp |
| `cte_and_streaming` | 5 | 0.0% | **100.0%** | +100.0 pp |
| `multi_table_join` | 6 | 0.0% | **100.0%** | +100.0 pp |
| `ops_diagnostics` | 3 | 0.0% | **66.7%** | +66.7 pp |
| `single_table_agg` | 10 | 100.0% | **100.0%** | +0.0 pp |

## Interpretation

- **Statistically significant improvement:** `schema_linked_repair` improves analytical Execution Accuracy by **+54.2 percentage points** (exact paired McNemar $p = 0.000244 < 0.001$, with 13 questions fixed and 0 regressions).
- **Zero safety regressions:** Both strategies enforce `SQLGuard` (`sqlglot` T-SQL AST validator + table allowlist + `TOP (N)` injection), blocking **100% (6/6)** of DDL/DML/exfiltration/system-catalog attacks.
