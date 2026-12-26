# F5: `lakehouse-router-ds` — Calibrated Cost-Sensitive LLM Router DS + Databricks Free Edition Export

Trains and evaluates a leakage-free **calibrated cost-sensitive LLM routing classifier** (`fast` vs. `strong`) anchored to **F4's Gold Delta/Parquet telemetry** (`556` spine rows) across **1,200 multi-domain prompts** (`60/20/20` group split by `prompt_sha256`), comparing **Logistic Regression**, **LightGBM (+ SHAP)**, and **Embedding MLP (384-dim `BAAI/bge-small-en-v1.5`)** with held-out **Platt & Isotonic calibration**, **MLflow 3.19** tracking, **Cost-Quality Pareto optimization**, and ready-to-import **Databricks Free Edition** notebooks.

## Held-Out Test Results ([router_eval_report.md](docs/router_eval_report.md))

| Model Family | Best Calib | ROC-AUC | PR-AUC | Brier | ECE (10-bin) | Sweet-Spot $\tau^*$ | Quality Retained | Cost / 1k Reqs | Savings vs Strong |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `Always-Fast (gpt-4o-mini)` | — | — | — | — | — | `1.00` | `60.5%` (`56.2%`) | `\$0.0869` | `95.5%` |
| `Always-Strong (gpt-4o)` | — | — | — | — | — | `0.00` | `100.0%` (`92.9%`) | `\$1.9134` | `0.0%` |
| **`logreg`** | `platt` | **0.8363** | 0.6835 | 0.1566 | 0.0715 | `0.45` | `95.5%` (`88.8%`) | `\$1.0919` | **`-42.9%`** |
| **`lightgbm`** *(exported for P2)* | `platt` | 0.8287 | 0.6985 | 0.1589 | **0.0388** | `0.46` | `95.1%` (`88.3%`) | `\$1.0634` | **`-44.4%`** |
| **`embedding_mlp`** (`bge-small`) | `platt` | 0.8357 | **0.7191** | **0.1555** | 0.0459 | `0.53` | `95.1%` (`88.3%`) | `\$1.0608` | **`-44.6%`** |

### Key Data Science Insights
1. **Platt Scaling Beats Isotonic Regression on 240 Calibration Rows:** Platt scaling cut LightGBM's 10-bin ECE by **48%** (`0.0740 -> 0.0388`) while preserving exact ranking granularity, whereas Isotonic regression overfitted into coarse step plateaus (degrading AUC and Brier across all 3 families).
2. **44.4% Inference Cost Reduction at >95% Quality Retention:** At Pareto threshold $\tau^* = 0.46$, the calibrated LightGBM router routes ~49% of routine traffic to `gpt-4o-mini` and ~51% of hard traffic to `gpt-4o`, saving **44.4%** (`\$1.06` vs `\$1.91` per 1k requests) with sub-millisecond CPU inference (`models/calibrated_router.joblib` + [router_manifest.json](models/router_manifest.json)) ready for **P2 (`az-mlops-router-gpu`)**.
3. **SHAP Top Complexity Drivers:** `constraint_count` (`1.273`), `prompt_chars` (`0.491`), `sentence_count` (`0.405`), `code_token_ratio` (`0.378`), `word_count` (`0.291`), and `has_stacktrace` (`0.154`).

## Data Science Diagnostic Figures

![Calibration Reliability Diagrams](docs/figures/f5_calibration_reliability.png)

![LightGBM SHAP Feature Importance](docs/figures/f5_shap_importance.png)

![Cost-Quality Pareto Frontier](docs/figures/f5_pareto_frontier.png)

## System Architecture & ML Pipeline Diagrams

Generated via [scripts/generate_diagrams.py](scripts/generate_diagrams.py) (300-DPI PNG + SVG + Interactive HTML):

- **Style 2 — Cloud Icon Clusters:** [PNG](docs/diagrams/f5_cloud_icon_clusters.png) · [SVG](docs/diagrams/f5_cloud_icon_clusters.svg) · [Interactive HTML](docs/diagrams/f5_cloud_icon_clusters.html)
- **Style 3 — ByteByteGo Illustrated Flow:** [PNG](docs/diagrams/f5_bytebytego_flow.png) · [SVG](docs/diagrams/f5_bytebytego_flow.svg) · [Interactive HTML](docs/diagrams/f5_bytebytego_flow.html)
- **Style 6 — ML Training & Calibration Pipeline:** [PNG](docs/diagrams/f5_ml_pipeline.png) · [SVG](docs/diagrams/f5_ml_pipeline.svg)

![F5 Cloud Icon Clusters](docs/diagrams/f5_cloud_icon_clusters.png)

![F5 ByteByteGo Illustrated Flow](docs/diagrams/f5_bytebytego_flow.png)

![F5 ML Pipeline](docs/diagrams/f5_ml_pipeline.png)

## Databricks Free Edition Export Pack
- [databricks/f5_router_lakehouse_notebook.py](databricks/f5_router_lakehouse_notebook.py) — Serverless PySpark + Unity Catalog + MLflow notebook
- [databricks/lakeflow_medallion.sql](databricks/lakeflow_medallion.sql) — Lakeflow Declarative Pipelines Bronze/Silver/Gold SQL
- [databricks/sql_warehouse_queries.sql](databricks/sql_warehouse_queries.sql) — 2X-Small SQL Warehouse FinOps & cacheability queries
