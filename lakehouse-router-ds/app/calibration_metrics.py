from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score


def expected_calibration_error(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Computes 10-bin Expected Calibration Error (ECE)."""
    y_true = np.asarray(y_true, dtype=np.float64)
    y_prob = np.clip(np.asarray(y_prob, dtype=np.float64), 0.0, 1.0)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        mask = (y_prob >= lo) & (y_prob <= hi if i == n_bins - 1 else y_prob < hi)
        if not np.any(mask):
            continue
        acc = float(y_true[mask].mean())
        conf = float(y_prob[mask].mean())
        ece += (mask.sum() / n) * abs(acc - conf)
    return float(ece)


class PlattCalibrator:
    """Post-hoc Platt (sigmoid) probability calibrator fit strictly on held-out calibration fold."""

    def __init__(self) -> None:
        self._lr = LogisticRegression(solver="lbfgs")

    @staticmethod
    def _logit(p: np.ndarray) -> np.ndarray:
        p_clip = np.clip(np.asarray(p, dtype=np.float64), 1e-6, 1.0 - 1e-6)
        return np.log(p_clip / (1.0 - p_clip)).reshape(-1, 1)

    def fit(self, probs_calib: np.ndarray, y_calib: np.ndarray) -> PlattCalibrator:
        self._lr.fit(self._logit(probs_calib), np.asarray(y_calib, dtype=int))
        return self

    def predict(self, probs: np.ndarray) -> np.ndarray:
        return self._lr.predict_proba(self._logit(probs))[:, 1]


class IsotonicCalibrator:
    """Post-hoc Isotonic Regression calibrator fit strictly on held-out calibration fold."""

    def __init__(self) -> None:
        self._iso = IsotonicRegression(y_min=0.001, y_max=0.999, out_of_bounds="clip")

    def fit(self, probs_calib: np.ndarray, y_calib: np.ndarray) -> IsotonicCalibrator:
        self._iso.fit(np.asarray(probs_calib, dtype=np.float64), np.asarray(y_calib, dtype=np.float64))
        return self

    def predict(self, probs: np.ndarray) -> np.ndarray:
        return np.asarray(self._iso.predict(np.asarray(probs, dtype=np.float64)), dtype=np.float64)


def score_probabilities(y_true: np.ndarray, y_prob: np.ndarray) -> dict[str, float]:
    y_t = np.asarray(y_true, dtype=int)
    y_p = np.clip(np.asarray(y_prob, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    return {
        "roc_auc": round(float(roc_auc_score(y_t, y_p)), 4),
        "pr_auc": round(float(average_precision_score(y_t, y_p)), 4),
        "brier": round(float(brier_score_loss(y_t, y_p)), 4),
        "ece": round(expected_calibration_error(y_t, y_p, n_bins=10), 4),
    }


def bootstrap_ci_metric(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    metric_fn: Callable[[np.ndarray, np.ndarray], float],
    n_resamples: int = 2000,
    seed: int = 42,
) -> tuple[float, float, float]:
    y_t = np.asarray(y_true, dtype=int)
    y_p = np.asarray(y_prob, dtype=np.float64)
    point = float(metric_fn(y_t, y_p))
    rng = np.random.default_rng(seed)
    vals = []
    n = len(y_t)
    for _ in range(n_resamples):
        idx = rng.integers(0, n, size=n)
        if len(np.unique(y_t[idx])) < 2:
            continue
        vals.append(float(metric_fn(y_t[idx], y_p[idx])))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return point, float(lo), float(hi)


def paired_brier_permutation_test(
    y_true: np.ndarray,
    prob_a: np.ndarray,
    prob_b: np.ndarray,
    n_resamples: int = 10_000,
    seed: int = 42,
) -> dict[str, float]:
    """Paired sign-flip permutation test on per-sample squared error (Brier(B) - Brier(A))."""
    y_t = np.asarray(y_true, dtype=np.float64)
    se_a = (np.asarray(prob_a, dtype=np.float64) - y_t) ** 2
    se_b = (np.asarray(prob_b, dtype=np.float64) - y_t) ** 2
    diffs = se_b - se_a
    obs = float(diffs.mean())

    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(n_resamples, len(diffs)))
    perm_means = (signs * diffs).mean(axis=1)
    p_val = float((np.abs(perm_means) >= abs(obs) - 1e-12).mean())

    idx = rng.integers(0, len(diffs), size=(n_resamples, len(diffs)))
    boot = diffs[idx].mean(axis=1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"mean_diff": obs, "ci_lo": float(lo), "ci_hi": float(hi), "p_value": p_val}


def compute_pareto_curve(df_test: pd.DataFrame, y_prob: np.ndarray) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Sweeps routing threshold tau in [0, 1]: route to STRONG iff p_hat >= tau.
    Evaluates realized accuracy, USD cost per 1k requests, cost savings vs Always-Strong,
    and identifies the sweet-spot threshold retaining >= 95% of Always-Strong quality at min cost.
    """
    y_p = np.asarray(y_prob, dtype=np.float64)
    fast_ok = df_test["fast_correct"].to_numpy(dtype=np.float64)
    strong_ok = df_test["strong_correct"].to_numpy(dtype=np.float64)
    fast_cost = df_test["fast_cost_usd"].to_numpy(dtype=np.float64)
    strong_cost = df_test["strong_cost_usd"].to_numpy(dtype=np.float64)
    fast_lat = df_test["fast_latency_ms"].to_numpy(dtype=np.float64)
    strong_lat = df_test["strong_latency_ms"].to_numpy(dtype=np.float64)

    always_strong_qual = float(strong_ok.mean())
    always_strong_cost_1k = float(strong_cost.mean() * 1000.0)
    always_fast_qual = float(fast_ok.mean())
    always_fast_cost_1k = float(fast_cost.mean() * 1000.0)

    thresholds = np.unique(
        np.concatenate([np.linspace(0.0, 1.0, 51), np.quantile(y_p, np.linspace(0.0, 1.0, 101)), [1.01]])
    )
    records = []
    for tau in thresholds:
        use_strong = y_p >= tau
        qual = float(np.where(use_strong, strong_ok, fast_ok).mean())
        cost_1k = float(np.where(use_strong, strong_cost, fast_cost).mean() * 1000.0)
        lat_ms = float(np.where(use_strong, strong_lat, fast_lat).mean())
        strong_pct = float(use_strong.mean() * 100.0)
        savings_pct = (1.0 - cost_1k / max(always_strong_cost_1k, 1e-12)) * 100.0
        qual_retention_pct = (qual / max(always_strong_qual, 1e-12)) * 100.0
        records.append(
            {
                "threshold": round(float(min(tau, 1.0)), 4),
                "quality": round(qual, 4),
                "quality_retention_pct": round(qual_retention_pct, 2),
                "cost_per_1k_usd": round(cost_1k, 4),
                "cost_savings_pct": round(savings_pct, 2),
                "strong_route_pct": round(strong_pct, 2),
                "mean_latency_ms": round(lat_ms, 1),
            }
        )
    curve = pd.DataFrame(records).sort_values("cost_per_1k_usd").reset_index(drop=True)

    # Sweet-spot operating point: minimum cost retaining >= 95.0% of Always-Strong quality
    eligible = curve[curve["quality_retention_pct"] >= 95.0]
    if len(eligible) > 0:
        best_row = eligible.sort_values(by=["cost_per_1k_usd", "quality"], ascending=[True, False]).iloc[0]
    else:
        best_row = curve.sort_values(by="quality", ascending=False).iloc[0]

    summary = {
        "always_fast_quality": round(always_fast_qual, 4),
        "always_fast_cost_1k_usd": round(always_fast_cost_1k, 4),
        "always_strong_quality": round(always_strong_qual, 4),
        "always_strong_cost_1k_usd": round(always_strong_cost_1k, 4),
        "sweet_spot": best_row.to_dict(),
    }
    return curve, summary
