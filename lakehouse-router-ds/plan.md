# Project F5: `lakehouse-router-ds` — Medallion Lakehouse + Calibrated Cost-Sensitive LLM Routing DS

**Track:** Free (Local MLflow + Databricks Free Edition export, **\$0**)  
**Roles targeted:** Data Scientist · AI Engineer · AI Systems Engineer  
**Primary objective:** Build a production-grade, leakage-free **calibrated cost-sensitive LLM routing classifier** (`fast` vs. `strong` route) combining **F4's Gold Delta/Parquet telemetry** (`router_training_features.parquet`) with a 1,200-prompt multi-benchmark complexity dataset, comparing **Logistic Regression vs. LightGBM vs. Embedding MLP (`BAAI/bge-small-en-v1.5`)**, applying **Platt & Isotonic calibration** (Brier score + ECE), computing **SHAP** explanations, tracing the **Cost-Quality Pareto Frontier**, logging every run to **MLflow**, and packaging ready-to-import **Databricks Free Edition** notebooks (Serverless PySpark, Lakeflow, SQL Warehouse).

---

## 1. End-to-End Spine Connection

- **Input from F1 + F4:** Reads F4's Gold feature table (`streamlab/data/lakehouse/gold/router_training_features.parquet`, 556 rows) to calibrate realistic cost/latency distributions (`fast` vs `strong`) alongside 1,200 labeled routing prompts across `gsm8k`, `mbpp`, `sql_gen`, `sre_triage`, `rag_qa`, and `classification`.
- **Output to P2 (`az-mlops-router-gpu`):** Exports the winning calibrated router (`models/calibrated_router.joblib` + `models/router_manifest.json`) with its Pareto-optimal probability threshold $\tau^*$ so P2 can serve real-time cost-sensitive routing in front of Foundry vs. AKS vLLM.

---

## 2. Data Science & Evaluation Rigor

1. **Zero-Leakage Splitting:** Stratified **60% train / 20% calibration / 20% held-out test** grouped strictly by `prompt_sha256`.
2. **Three Model Families:**
   - `logreg`: L2-regularized Logistic Regression over standardized tabular complexity features + dataset one-hot encoding.
   - `lightgbm`: Gradient-boosted decision trees (`LGBMClassifier`) + exact **SHAP `TreeExplainer`** global & local attributions.
   - `embedding_mlp`: Neural MLP (`MLPClassifier`) over **384-dim `BAAI/bge-small-en-v1.5` embeddings** (reusing `D:\azure-project-suite\.cache\fastembed` at \$0) concatenated with standardized tabular complexity features.
3. **Post-Hoc Calibration:** Fit **Platt Scaling (Sigmoid)** and **Isotonic Regression** exclusively on the 20% calibration split; report test-set **ROC-AUC, PR-AUC, Brier Score, and Expected Calibration Error (ECE)** with **10,000-resample bootstrap 95% CIs** and **paired permutation tests**.
4. **Cost-Sensitive Pareto Optimization:** Sweep routing threshold $\tau \in [0, 1]$ (`route = strong` iff $\hat{p}(\text{needs\_strong} \mid x) \ge \tau$) to plot **Quality Achieved vs. Relative Inference Cost (%)**, comparing against `Always-Fast`, `Always-Strong`, and `Random Routing` baselines.

---

## 3. Databricks Free Edition Export Pack (`databricks/`)

- `databricks/f5_router_lakehouse_notebook.py`: Serverless PySpark + Delta Lake + MLflow Databricks notebook source ready for one-click import into Databricks Free Edition.
- `databricks/lakeflow_medallion.sql`: Lakeflow Declarative Pipelines Bronze → Silver → Gold SQL.
- `databricks/sql_warehouse_queries.sql`: 2X-Small SQL Warehouse FinOps & Router Calibration dashboard queries.

---

## 4. Visual Artifacts & Mandatory Diagrams

- **DS Diagnostic Figures (`docs/figures/`):**
  1. `f5_calibration_reliability.png` — Reliability curve + Brier/ECE comparison (Raw vs Platt vs Isotonic)
  2. `f5_shap_importance.png` — LightGBM SHAP mean `|SHAP|` feature importance bar chart
  3. `f5_pareto_frontier.png` — Cost-Quality Pareto Frontier comparing all 3 calibrated routers vs baselines
- **Mandatory Architecture Diagrams (`docs/diagrams/`, per `GEMINI.md`):**
  1. Style 2 — Cloud Icon Clusters (`f5_cloud_icon_clusters.{png,svg,html}`)
  2. Style 3 — ByteByteGo Illustrated Flow (`f5_bytebytego_flow.{png,svg,html}`)
  3. Style 6 — ML Training, Calibration & Serving Pipeline (`f5_ml_pipeline.{png,svg}`)
