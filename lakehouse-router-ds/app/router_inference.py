from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from app.dataset import CATEGORICAL_FEATURES, NUMERIC_FEATURES, extract_prompt_features


@dataclass
class RoutingDecision:
    route: str
    prob_needs_strong: float
    threshold: float
    model_name: str
    calibration: str


class CalibratedRouter:
    """
    Production-ready calibrated LLM router artifact exported by F5 and served by P2.
    """

    def __init__(self, bundle: dict[str, Any]) -> None:
        self.bundle = bundle
        self.pipeline = bundle["pipeline"]
        self.calibrator = bundle["calibrator"]
        self.threshold = float(bundle["threshold"])
        self.model_name = str(bundle["model_name"])
        self.calibration = str(bundle["calibration"])

    @classmethod
    def load(cls, path: str | Path) -> CalibratedRouter:
        return cls(joblib.load(path))

    def predict_proba(self, prompt: str, dataset_tag: str = "prod_replay") -> float:
        feats = extract_prompt_features(prompt, dataset_tag)
        df = pd.DataFrame([feats])[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
        raw_p = self.pipeline.predict_proba(df)[:, 1]
        cal_p = self.calibrator.predict(raw_p) if self.calibrator is not None else raw_p
        return float(cal_p[0])

    def route(self, prompt: str, dataset_tag: str = "prod_replay") -> RoutingDecision:
        prob = self.predict_proba(prompt, dataset_tag)
        chosen = "strong" if prob >= self.threshold else "fast"
        return RoutingDecision(
            route=chosen,
            prob_needs_strong=round(prob, 4),
            threshold=self.threshold,
            model_name=self.model_name,
            calibration=self.calibration,
        )
