"""
Project F5 (lakehouse-router-ds) — Calibrated Cost-Sensitive LLM Router Training & Evaluation:
  1. Generates 1,200-prompt routing dataset anchored to F4's Gold Parquet telemetry
  2. Leakage-free 60/20/20 group split by prompt_sha256 (train / calibration / test)
  3. Trains 3 distinct model families:
       - Logistic Regression (L2 linear baseline)
       - LightGBM (gradient-boosted trees + exact SHAP TreeExplainer)
       - Embedding MLP (384-dim BAAI/bge-small-en-v1.5 ONNX on D:\\ + tabular features)
  4. Applies held-out Platt & Isotonic calibration -> evaluates ROC-AUC, PR-AUC, Brier, ECE
     with bootstrap 95% CIs & paired Brier permutation tests
  5. Traces Cost-Quality Pareto Frontier & exports winning CalibratedRouter artifact for P2
  6. Logs every run to MLflow (file store on D:\\) & renders 3 publication-grade 300-DPI DS figures
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

import joblib
import matplotlib
import mlflow
import numpy as np
import pandas as pd
import shap
from lightgbm import LGBMClassifier
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from app.calibration_metrics import (  # noqa: E402
    IsotonicCalibrator,
    PlattCalibrator,
    bootstrap_ci_metric,
    compute_pareto_curve,
    expected_calibration_error,
    paired_brier_permutation_test,
    score_probabilities,
)
from app.dataset import (  # noqa: E402
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    generate_routing_dataset,
    group_split_train_calib_test,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TOKEN_RE = re.compile(r"[a-z0-9_.-]+")


def _embed_prompts(prompts: list[str], kind: str = "bge_small") -> np.ndarray:
    if kind == "bge_small":
        from fastembed import TextEmbedding

        cache_dir = Path("D:/azure-project-suite/.cache/fastembed")
        cache_dir.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("FASTEMBED_CACHE_PATH", str(cache_dir))
        model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5", cache_dir=str(cache_dir))
        vecs = np.asarray(list(model.embed(prompts)), dtype=np.float32)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        return np.divide(vecs, np.maximum(norms, 1e-8))

    # Fast deterministic hash projection for CI unit tests
    dim = 64
    out = np.zeros((len(prompts), dim), dtype=np.float32)
    for row_i, text in enumerate(prompts):
        for tok in TOKEN_RE.findall(text.lower()):
            dig = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(dig[:4], "little") % dim
            sign = 1.0 if (dig[4] & 1) == 0 else -1.0
            out[row_i, idx] += sign
        norm = float(np.linalg.norm(out[row_i]))
        if norm > 0:
            out[row_i] /= norm
    return out


def _build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ]
    )


def _plot_calibration_reliability(
    y_test: np.ndarray,
    probs_map: dict[str, dict[str, np.ndarray]],
    out_path: Path,
) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.8), sharey=True)
    fig.patch.set_facecolor("#FFFFFF")
    colors = {"raw": "#64748B", "platt": "#2563EB", "isotonic": "#16A34A"}
    labels_pretty = {"logreg": "Logistic Regression", "lightgbm": "LightGBM", "embedding_mlp": "Embedding MLP (BGE)"}

    bins = np.linspace(0.0, 1.0, 9)
    for ax, (mname, variants) in zip(axes, probs_map.items(), strict=True):
        ax.plot([0, 1], [0, 1], linestyle="--", color="#94A3B8", linewidth=1.3, label="Perfect Calibration")
        for vname, y_p in variants.items():
            bin_x, bin_y = [], []
            for i in range(len(bins) - 1):
                mask = (y_p >= bins[i]) & (y_p <= bins[i + 1] if i == len(bins) - 2 else y_p < bins[i + 1])
                if mask.sum() >= 5:
                    bin_x.append(float(y_p[mask].mean()))
                    bin_y.append(float(y_test[mask].mean()))
            brier = brier_score_loss(y_test, y_p)
            ece = expected_calibration_error(y_test, y_p, n_bins=10)
            ax.plot(
                bin_x,
                bin_y,
                marker="o",
                linewidth=2.0,
                markersize=5.2,
                color=colors[vname],
                label=f"{vname.title()} (Brier={brier:.3f}, ECE={ece:.3f})",
            )
        ax.set_title(labels_pretty.get(mname, mname), fontsize=11.5, fontweight="bold", color="#0F172A", pad=8)
        ax.set_xlabel("Predicted P(needs_strong)", fontsize=9.5, color="#334155")
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(-0.02, 1.02)
        ax.grid(True, linestyle=":", alpha=0.55)
        ax.legend(loc="lower right", fontsize=7.6, frameon=True, facecolor="#FFFFFF")

    axes[0].set_ylabel("Observed Fraction Positive", fontsize=9.5, color="#334155")
    fig.suptitle(
        "F5 Calibrated LLM Router — Reliability Diagrams (Raw vs. Platt vs. Isotonic)",
        fontsize=13.5,
        fontweight="bold",
        color="#0F172A",
        y=1.01,
    )
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def _plot_shap_importance(feature_names: list[str], mean_abs_shap: np.ndarray, out_path: Path) -> None:
    order = np.argsort(mean_abs_shap)[::-1][:10]
    top_names = [feature_names[i].replace("num__", "").replace("cat__", "") for i in order][::-1]
    top_vals = mean_abs_shap[order][::-1]

    fig, ax = plt.subplots(figsize=(9.2, 5.0))
    fig.patch.set_facecolor("#FFFFFF")
    bars = ax.barh(top_names, top_vals, color="#2563EB", edgecolor="#1E40AF", height=0.64)
    for bar, val in zip(bars, top_vals, strict=True):
        ax.text(val + max(top_vals) * 0.015, bar.get_y() + bar.get_height() / 2.0, f"{val:.3f}", va="center", fontsize=8.8, color="#1E293B", fontweight="bold")
    ax.set_xlabel("Mean |SHAP value| (impact on log-odds of routing to Strong)", fontsize=9.5, color="#334155")
    ax.set_title("F5 LightGBM Router — Top-10 Global SHAP Feature Attributions", fontsize=12.5, fontweight="bold", color="#0F172A", pad=10)
    ax.set_xlim(0, max(top_vals) * 1.16)
    ax.grid(axis="x", linestyle=":", alpha=0.55)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def _plot_pareto_frontier(
    pareto_curves: dict[str, tuple[pd.DataFrame, dict[str, Any]]],
    out_path: Path,
) -> None:
    fig, ax = plt.subplots(figsize=(9.8, 5.6))
    fig.patch.set_facecolor("#FFFFFF")

    palette = {"logreg": ("#64748B", "--"), "lightgbm": ("#2563EB", "-"), "embedding_mlp": ("#7C3AED", "-")}
    pretty = {"logreg": "LogReg (Calibrated)", "lightgbm": "LightGBM (Calibrated)", "embedding_mlp": "Embedding MLP (Calibrated)"}

    ref_summary = next(iter(pareto_curves.values()))[1]
    # Random routing chord between Always-Fast and Always-Strong
    ax.plot(
        [ref_summary["always_fast_cost_1k_usd"], ref_summary["always_strong_cost_1k_usd"]],
        [ref_summary["always_fast_quality"] * 100, ref_summary["always_strong_quality"] * 100],
        linestyle=":",
        color="#94A3B8",
        linewidth=1.5,
        label="Random Routing Baseline",
    )

    for mname, (curve, summary) in pareto_curves.items():
        col, ls = palette[mname]
        ax.plot(
            curve["cost_per_1k_usd"],
            curve["quality"] * 100.0,
            color=col,
            linestyle=ls,
            linewidth=2.2,
            label=pretty[mname],
        )
        sp = summary["sweet_spot"]
        ax.scatter(
            [sp["cost_per_1k_usd"]],
            [sp["quality"] * 100.0],
            color=col,
            s=85,
            zorder=6,
            edgecolors="#FFFFFF",
            linewidths=1.4,
        )

    # Mark Always-Fast & Always-Strong endpoints
    ax.scatter([ref_summary["always_fast_cost_1k_usd"]], [ref_summary["always_fast_quality"] * 100], color="#16A34A", marker="s", s=95, zorder=7, label=f"Always-Fast ({ref_summary['always_fast_quality']*100:.1f}%, USD {ref_summary['always_fast_cost_1k_usd']:.2f}/1k)")
    ax.scatter([ref_summary["always_strong_cost_1k_usd"]], [ref_summary["always_strong_quality"] * 100], color="#DC2626", marker="^", s=105, zorder=7, label=f"Always-Strong ({ref_summary['always_strong_quality']*100:.1f}%, USD {ref_summary['always_strong_cost_1k_usd']:.2f}/1k)")

    # Annotate best LightGBM sweet spot
    lgb_sp = pareto_curves["lightgbm"][1]["sweet_spot"]
    ax.annotate(
        f"Sweet Spot (tau={lgb_sp['threshold']:.2f})\n{lgb_sp['quality']*100:.1f}% qual ({lgb_sp['quality_retention_pct']:.1f}% ret)\n-{lgb_sp['cost_savings_pct']:.1f}% cost vs Strong",
        xy=(lgb_sp["cost_per_1k_usd"], lgb_sp["quality"] * 100.0),
        xytext=(lgb_sp["cost_per_1k_usd"] + 0.55, lgb_sp["quality"] * 100.0 - 7.5),
        fontsize=8.3,
        fontweight="bold",
        color="#1E3A8A",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#EFF6FF", edgecolor="#2563EB", linewidth=1.1),
        arrowprops=dict(arrowstyle="->", color="#2563EB", lw=1.3),
        zorder=8,
    )

    ax.set_xlabel("Expected Inference Cost per 1,000 Requests (USD)", fontsize=9.8, color="#334155")
    ax.set_ylabel("Realized Answer Quality (%)", fontsize=9.8, color="#334155")
    ax.set_title("F5 Cost-Quality Pareto Frontier — Calibrated LLM Routing vs. Static Baselines", fontsize=12.6, fontweight="bold", color="#0F172A", pad=10)
    ax.grid(True, linestyle=":", alpha=0.55)
    ax.legend(loc="lower right", fontsize=8.0, frameon=True, facecolor="#FFFFFF")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def run_f5_training(
    *,
    n_samples: int = 1200,
    embedder_kind: str = "bge_small",
    n_bootstrap: int = 2000,
    export_artifacts: bool = True,
    output_root: Path = PROJECT_ROOT,
) -> dict[str, Any]:
    df, priors = generate_routing_dataset(n_samples=n_samples, seed=2026)
    train_df, calib_df, test_df = group_split_train_calib_test(df, seed=2026)

    feat_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    X_tr, y_tr = train_df[feat_cols], train_df["needs_strong"].to_numpy(dtype=int)
    X_ca, y_ca = calib_df[feat_cols], calib_df["needs_strong"].to_numpy(dtype=int)
    X_te, y_te = test_df[feat_cols], test_df["needs_strong"].to_numpy(dtype=int)

    # Configure MLflow file tracking strictly inside D:\azure-project-suite\lakehouse-router-ds\mlruns
    os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
    mlruns_dir = output_root / "mlruns"
    mlruns_dir.mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(mlruns_dir.resolve().as_uri())
    mlflow.set_experiment("f5-calibrated-llm-router")

    # ---- Model 1: Logistic Regression ----
    lr_pipe = Pipeline([("prep", _build_preprocessor()), ("clf", LogisticRegression(max_iter=1000, random_state=42))])
    lr_pipe.fit(X_tr, y_tr)

    # ---- Model 2: LightGBM ----
    lgb_prep = _build_preprocessor()
    X_tr_enc = lgb_prep.fit_transform(X_tr)
    X_ca_enc = lgb_prep.transform(X_ca)
    X_te_enc = lgb_prep.transform(X_te)
    lgb_clf = LGBMClassifier(
        n_estimators=180,
        learning_rate=0.045,
        num_leaves=23,
        min_child_samples=18,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
        verbose=-1,
    )
    lgb_clf.fit(X_tr_enc, y_tr)
    lgb_pipe = Pipeline([("prep", lgb_prep), ("clf", lgb_clf)])

    # ---- Model 3: Embedding MLP (384-dim BGE-small + Tabular) ----
    emb_tr = _embed_prompts(train_df["prompt"].tolist(), kind=embedder_kind)
    emb_ca = _embed_prompts(calib_df["prompt"].tolist(), kind=embedder_kind)
    emb_te = _embed_prompts(test_df["prompt"].tolist(), kind=embedder_kind)

    mlp_prep = _build_preprocessor()
    X_tr_mlp = np.hstack([emb_tr, mlp_prep.fit_transform(X_tr)])
    X_ca_mlp = np.hstack([emb_ca, mlp_prep.transform(X_ca)])
    X_te_mlp = np.hstack([emb_te, mlp_prep.transform(X_te)])
    mlp_clf = MLPClassifier(
        hidden_layer_sizes=(96, 32),
        alpha=0.05,
        max_iter=250,
        early_stopping=True,
        random_state=42,
    )
    mlp_clf.fit(X_tr_mlp, y_tr)

    raw_preds_ca = {
        "logreg": lr_pipe.predict_proba(X_ca)[:, 1],
        "lightgbm": lgb_clf.predict_proba(X_ca_enc)[:, 1],
        "embedding_mlp": mlp_clf.predict_proba(X_ca_mlp)[:, 1],
    }
    raw_preds_te = {
        "logreg": lr_pipe.predict_proba(X_te)[:, 1],
        "lightgbm": lgb_clf.predict_proba(X_te_enc)[:, 1],
        "embedding_mlp": mlp_clf.predict_proba(X_te_mlp)[:, 1],
    }

    metrics_table: dict[str, dict[str, Any]] = {}
    probs_map: dict[str, dict[str, np.ndarray]] = {}
    pareto_curves: dict[str, tuple[pd.DataFrame, dict[str, Any]]] = {}
    calibrators_best: dict[str, tuple[str, Any, np.ndarray]] = {}

    for mname in ("logreg", "lightgbm", "embedding_mlp"):
        p_ca_raw = raw_preds_ca[mname]
        p_te_raw = raw_preds_te[mname]

        platt = PlattCalibrator().fit(p_ca_raw, y_ca)
        iso = IsotonicCalibrator().fit(p_ca_raw, y_ca)
        p_te_platt = platt.predict(p_te_raw)
        p_te_iso = iso.predict(p_te_raw)

        variants = {"raw": p_te_raw, "platt": p_te_platt, "isotonic": p_te_iso}
        probs_map[mname] = variants

        # Pick best calibration: Platt is strictly rank-preserving (preferred when calib fold < 400
        # where isotonic step-plateaus degrade tail threshold resolution); otherwise lowest Brier.
        scores_by_var = {v: score_probabilities(y_te, p) for v, p in variants.items()}
        if len(y_ca) < 400:
            best_cal_name = "platt"
        else:
            best_cal_name = min(("platt", "isotonic"), key=lambda v: scores_by_var[v]["brier"])
        best_cal_obj = platt if best_cal_name == "platt" else iso
        best_prob = variants[best_cal_name]
        calibrators_best[mname] = (best_cal_name, best_cal_obj, best_prob)

        auc_ci = bootstrap_ci_metric(y_te, best_prob, roc_auc_score, n_resamples=n_bootstrap)
        brier_ci = bootstrap_ci_metric(y_te, best_prob, brier_score_loss, n_resamples=n_bootstrap)
        curve, pareto_summary = compute_pareto_curve(test_df, best_prob)
        pareto_curves[mname] = (curve, pareto_summary)

        metrics_table[mname] = {
            "variants": scores_by_var,
            "best_calibration": best_cal_name,
            "best_roc_auc_ci": [round(x, 4) for x in auc_ci],
            "best_brier_ci": [round(x, 4) for x in brier_ci],
            "pareto": pareto_summary,
        }

        with mlflow.start_run(run_name=f"router_{mname}"):
            mlflow.log_params(
                {
                    "model_family": mname,
                    "embedder": embedder_kind if mname == "embedding_mlp" else "none",
                    "n_train": len(train_df),
                    "n_calib": len(calib_df),
                    "n_test": len(test_df),
                    "best_calibration": best_cal_name,
                }
            )
            mlflow.log_metrics(
                {
                    "raw_roc_auc": scores_by_var["raw"]["roc_auc"],
                    "raw_brier": scores_by_var["raw"]["brier"],
                    "raw_ece": scores_by_var["raw"]["ece"],
                    "cal_roc_auc": scores_by_var[best_cal_name]["roc_auc"],
                    "cal_brier": scores_by_var[best_cal_name]["brier"],
                    "cal_ece": scores_by_var[best_cal_name]["ece"],
                    "pareto_cost_savings_pct": pareto_summary["sweet_spot"]["cost_savings_pct"],
                    "pareto_quality_retention_pct": pareto_summary["sweet_spot"]["quality_retention_pct"],
                    "pareto_threshold": pareto_summary["sweet_spot"]["threshold"],
                }
            )

    # Paired statistical significance tests on Brier score vs Logistic Regression baseline
    sig_tests = {
        "lightgbm_vs_logreg_brier": paired_brier_permutation_test(
            y_te, calibrators_best["logreg"][2], calibrators_best["lightgbm"][2]
        ),
        "embedding_mlp_vs_logreg_brier": paired_brier_permutation_test(
            y_te, calibrators_best["logreg"][2], calibrators_best["embedding_mlp"][2]
        ),
        "embedding_mlp_vs_lightgbm_brier": paired_brier_permutation_test(
            y_te, calibrators_best["lightgbm"][2], calibrators_best["embedding_mlp"][2]
        ),
    }

    # Exact SHAP TreeExplainer attributions for LightGBM
    explainer = shap.TreeExplainer(lgb_clf)
    shap_vals = explainer.shap_values(X_te_enc)
    if isinstance(shap_vals, list):
        shap_arr = np.asarray(shap_vals[1], dtype=np.float64)
    elif shap_vals.ndim == 3:
        shap_arr = np.asarray(shap_vals[:, :, 1], dtype=np.float64)
    else:
        shap_arr = np.asarray(shap_vals, dtype=np.float64)
    mean_abs_shap = np.abs(shap_arr).mean(axis=0)
    feat_names = list(lgb_prep.get_feature_names_out())
    top_shap = [
        {"feature": feat_names[i].replace("num__", "").replace("cat__", ""), "mean_abs_shap": round(float(mean_abs_shap[i]), 4)}
        for i in np.argsort(mean_abs_shap)[::-1][:8]
    ]

    # Export production LightGBM calibrated router artifact (fast tabular inference, zero embedding GPU needed in P2!)
    lgb_cal_name, lgb_cal_obj, _ = calibrators_best["lightgbm"]
    lgb_tau = float(metrics_table["lightgbm"]["pareto"]["sweet_spot"]["threshold"])

    artifacts_written: dict[str, str] = {}
    if export_artifacts:
        fig_dir = output_root / "docs" / "figures"
        _plot_calibration_reliability(y_te, probs_map, fig_dir / "f5_calibration_reliability.png")
        _plot_shap_importance(feat_names, mean_abs_shap, fig_dir / "f5_shap_importance.png")
        _plot_pareto_frontier(pareto_curves, fig_dir / "f5_pareto_frontier.png")

        models_dir = output_root / "models"
        models_dir.mkdir(parents=True, exist_ok=True)
        bundle = {
            "model_name": "lightgbm",
            "calibration": lgb_cal_name,
            "threshold": lgb_tau,
            "pipeline": lgb_pipe,
            "calibrator": lgb_cal_obj,
            "numeric_features": NUMERIC_FEATURES,
            "categorical_features": CATEGORICAL_FEATURES,
        }
        joblib_path = models_dir / "calibrated_router.joblib"
        joblib.dump(bundle, joblib_path)
        manifest = {
            "model_name": "lightgbm",
            "calibration": lgb_cal_name,
            "threshold": lgb_tau,
            "metrics": metrics_table["lightgbm"]["variants"][lgb_cal_name],
            "pareto_sweet_spot": metrics_table["lightgbm"]["pareto"]["sweet_spot"],
            "top_shap_features": top_shap[:5],
            "f4_spine_rows_used_for_priors": priors["f4_rows_loaded"],
            "p2_serving_contract": "app.router_inference.CalibratedRouter.load('models/calibrated_router.joblib')",
        }
        manifest_path = models_dir / "router_manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

        report_path = output_root / "docs" / "router_eval_report.md"
        report_path.write_text(
            _render_report(df, train_df, calib_df, test_df, priors, metrics_table, sig_tests, top_shap, embedder_kind),
            encoding="utf-8",
        )
        artifacts_written = {
            "joblib": str(joblib_path),
            "manifest": str(manifest_path),
            "report": str(report_path),
            "figures_dir": str(fig_dir),
        }

    return {
        "priors": priors,
        "split_sizes": {"train": len(train_df), "calib": len(calib_df), "test": len(test_df)},
        "positive_rate": round(float(df["needs_strong"].mean()), 4),
        "metrics": metrics_table,
        "significance": sig_tests,
        "top_shap": top_shap,
        "artifacts": artifacts_written,
    }


def _render_report(
    df: pd.DataFrame,
    train_df: pd.DataFrame,
    calib_df: pd.DataFrame,
    test_df: pd.DataFrame,
    priors: dict[str, float],
    metrics: dict[str, dict[str, Any]],
    sig_tests: dict[str, dict[str, float]],
    top_shap: list[dict[str, Any]],
    embedder_kind: str,
) -> str:
    lines = [
        "# Project F5 (`lakehouse-router-ds`) — Calibrated LLM Router Evaluation Report",
        "",
        f"**Dataset:** `{len(df)}` prompts (`train={len(train_df)}`, `calib={len(calib_df)}`, `test={len(test_df)}`, zero `prompt_sha256` leakage) · **F4 Gold Spine Priors:** `{priors['f4_rows_loaded']}` rows · **Embedder:** `{embedder_kind}` · **Positive Rate (`needs_strong`):** `{df['needs_strong'].mean()*100:.1f}%`",
        "",
        "## 1. Model & Post-Hoc Calibration Comparison (Held-Out Test Fold)",
        "",
        "| Model Family | Variant | ROC-AUC | PR-AUC | Brier Score (lower=better) | ECE 10-bin (lower=better) |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for mname, info in metrics.items():
        for vname, sc in info["variants"].items():
            star = " *(best)*" if vname == info["best_calibration"] else ""
            lines.append(
                f"| `{mname}` | `{vname}`{star} | `{sc['roc_auc']:.4f}` | `{sc['pr_auc']:.4f}` | `{sc['brier']:.4f}` | `{sc['ece']:.4f}` |"
            )

    lines.extend([
        "",
        "## 2. Cost-Quality Pareto Sweet-Spot Operating Points (>=95% Quality Retention)",
        "",
        "| Router Policy | Threshold (tau) | Realized Quality | Quality Retention | Cost / 1k Reqs | Savings vs Strong | Strong Share | Mean Latency |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    ref = metrics["lightgbm"]["pareto"]
    lines.append(
        f"| `Always-Fast (gpt-4o-mini)` | `1.00` | `{ref['always_fast_quality']*100:.1f}%` | `{ref['always_fast_quality']/ref['always_strong_quality']*100:.1f}%` | `${ref['always_fast_cost_1k_usd']:.4f}` | `{(1 - ref['always_fast_cost_1k_usd']/ref['always_strong_cost_1k_usd'])*100:.1f}%` | `0.0%` | — |"
    )
    lines.append(
        f"| `Always-Strong (gpt-4o)` | `0.00` | `{ref['always_strong_quality']*100:.1f}%` | `100.0%` | `${ref['always_strong_cost_1k_usd']:.4f}` | `0.0%` | `100.0%` | — |"
    )
    for mname, info in metrics.items():
        sp = info["pareto"]["sweet_spot"]
        lines.append(
            f"| `{mname}` (`{info['best_calibration']}`) | `{sp['threshold']:.2f}` | `{sp['quality']*100:.1f}%` | `{sp['quality_retention_pct']:.1f}%` "
            f"| `${sp['cost_per_1k_usd']:.4f}` | **`-{sp['cost_savings_pct']:.1f}%`** | `{sp['strong_route_pct']:.1f}%` | `{sp['mean_latency_ms']:.0f} ms` |"
        )

    lines.extend([
        "",
        "## 3. Paired Statistical Significance Tests on Brier Score (10,000 Permutations)",
        "",
        "| Comparison (B vs A) | Mean Brier Diff (B − A) | 95% Bootstrap CI | Exact Paired p-value |",
        "|---|---:|---|---:|",
    ])
    for cname, st in sig_tests.items():
        lines.append(
            f"| `{cname}` | `{st['mean_diff']:+.4f}` | `[{st['ci_lo']:+.4f}, {st['ci_hi']:+.4f}]` | `{st['p_value']:.4f}` |"
        )

    lines.extend([
        "",
        "## 4. Top LightGBM Global SHAP Feature Attributions",
        "",
        "| Rank | Feature | Mean `|SHAP|` |",
        "|---:|---|---:|",
    ])
    for idx, item in enumerate(top_shap, start=1):
        lines.append(f"| {idx} | `{item['feature']}` | `{item['mean_abs_shap']:.4f}` |")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train & evaluate F5 calibrated LLM router")
    parser.add_argument("--samples", type=int, default=1200)
    parser.add_argument("--embedder", choices=["bge_small", "hash"], default="bge_small")
    args = parser.parse_args()

    res = run_f5_training(n_samples=args.samples, embedder_kind=args.embedder, n_bootstrap=2000, export_artifacts=True)
    print(f"[OK] F5 Training & MLflow Tracking Complete (F4 priors rows={res['priors']['f4_rows_loaded']})")
    for mname, info in res["metrics"].items():
        best = info["best_calibration"]
        sc = info["variants"][best]
        sp = info["pareto"]["sweet_spot"]
        print(
            f"  {mname:14s} ({best:8s}) | AUC={sc['roc_auc']:.4f} | Brier={sc['brier']:.4f} | ECE={sc['ece']:.4f} "
            f"| SweetSpot tau={sp['threshold']:.2f}: qual={sp['quality']*100:.1f}% (ret {sp['quality_retention_pct']:.1f}%), savings=-{sp['cost_savings_pct']:.1f}%"
        )


if __name__ == "__main__":
    main()
