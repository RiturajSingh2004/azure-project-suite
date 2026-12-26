from __future__ import annotations

from pathlib import Path

from app.dataset import generate_routing_dataset, group_split_train_calib_test
from app.router_inference import CalibratedRouter
from app.train_and_eval import run_f5_training


def test_dataset_zero_leakage_group_split() -> None:
    df, _ = generate_routing_dataset(n_samples=300, seed=7)
    tr, ca, te = group_split_train_calib_test(df, seed=7)
    assert len(tr) + len(ca) + len(te) == 300
    assert not (set(tr["prompt_sha256"]) & set(ca["prompt_sha256"]))
    assert not (set(tr["prompt_sha256"]) & set(te["prompt_sha256"]))
    assert not (set(ca["prompt_sha256"]) & set(te["prompt_sha256"]))


def test_full_training_calibration_shap_pareto_and_artifact_inference(tmp_path: Path) -> None:
    res = run_f5_training(
        n_samples=360,
        embedder_kind="hash",
        n_bootstrap=200,
        export_artifacts=True,
        output_root=tmp_path,
    )
    for model_name in ("logreg", "lightgbm", "embedding_mlp"):
        best_cal = res["metrics"][model_name]["best_calibration"]
        sc = res["metrics"][model_name]["variants"][best_cal]
        assert sc["roc_auc"] >= 0.78
        assert sc["brier"] <= 0.22
        sp = res["metrics"][model_name]["pareto"]["sweet_spot"]
        assert sp["quality_retention_pct"] >= 94.0
        assert sp["cost_savings_pct"] >= 20.0

    assert len(res["top_shap"]) >= 5
    joblib_path = Path(res["artifacts"]["joblib"])
    assert joblib_path.exists()
    assert (tmp_path / "docs" / "figures" / "f5_pareto_frontier.png").exists()

    # Round-trip inference test (simulates P2 serving the F5 artifact!)
    router = CalibratedRouter.load(joblib_path)
    easy = router.route("Classify the sentiment of this support ticket as positive or negative.", "classification")
    hard = router.route(
        "Prove step-by-step why a distributed quorum with packet loss violates linearizability and implement a dynamic programming O(n log n) scheduler.",
        "gsm8k",
    )
    assert hard.prob_needs_strong > easy.prob_needs_strong
    assert easy.route in {"fast", "strong"}
    assert hard.route == "strong"
