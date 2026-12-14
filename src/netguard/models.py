"""Unsupervised anomaly detectors: Isolation Forest, LOF and an Autoencoder.

All detectors share the same preprocessing (log transform + scaling of numeric
features, one-hot encoding of categorical features) and expose a common API:
``score`` returns an anomaly score where higher means more anomalous, and
``risk`` rescales it so that the decision threshold equals 1.0.
"""

from __future__ import annotations

import itertools
import time
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.neighbors import LocalOutlierFactor
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from .etl import CATEGORICAL_FEATURES, CATEGORY_LEVELS, FEATURES, NUMERIC_FEATURES

MODEL_TYPES = ("isolation_forest", "lof", "autoencoder")


def _log1p_clip(x):
    return np.log1p(np.clip(x, 0, None))


def build_preprocessor() -> ColumnTransformer:
    numeric = Pipeline(
        [
            ("log", FunctionTransformer(_log1p_clip, feature_names_out="one-to-one")),
            ("scale", StandardScaler()),
        ]
    )
    categorical = OneHotEncoder(
        categories=[CATEGORY_LEVELS[c] + ["other"] for c in CATEGORICAL_FEATURES],
        handle_unknown="ignore",
        sparse_output=False,
    )
    return ColumnTransformer(
        [("num", numeric, NUMERIC_FEATURES), ("cat", categorical, CATEGORICAL_FEATURES)]
    )


@dataclass
class AnomalyDetector:
    """Preprocessor + unsupervised estimator + calibrated decision threshold."""

    model_type: str
    params: dict
    seed: int = 42
    preprocessor: ColumnTransformer | None = None
    estimator: object | None = None
    threshold: float = 0.0
    baseline: float = 0.0
    train_rows: int = 0
    fit_seconds: float = 0.0
    feature_names: list[str] = field(default_factory=lambda: list(FEATURES))

    def _make_estimator(self):
        if self.model_type == "isolation_forest":
            return IsolationForest(random_state=self.seed, n_jobs=-1, **self.params)
        if self.model_type == "lof":
            return LocalOutlierFactor(novelty=True, n_jobs=-1, **self.params)
        if self.model_type == "autoencoder":
            params = dict(self.params)
            params["hidden_layer_sizes"] = tuple(params["hidden_layer_sizes"])
            return MLPRegressor(
                activation="relu",
                early_stopping=True,
                random_state=self.seed,
                **params,
            )
        raise ValueError(f"Unknown model type: {self.model_type}")

    def fit(self, df: pd.DataFrame) -> AnomalyDetector:
        start = time.perf_counter()
        self.preprocessor = build_preprocessor()
        x = self.preprocessor.fit_transform(df[FEATURES])
        self.estimator = self._make_estimator()
        if self.model_type == "autoencoder":
            self.estimator.fit(x, x)  # learn to reconstruct normal traffic
        else:
            self.estimator.fit(x)
        self.train_rows = len(df)
        self.fit_seconds = time.perf_counter() - start
        train_scores = self.score(df)
        self.baseline = float(np.median(train_scores))
        # Default threshold: 99th percentile of training scores (1% alert budget).
        self.threshold = float(np.quantile(train_scores, 0.99))
        return self

    def score(self, df: pd.DataFrame) -> np.ndarray:
        x = self.preprocessor.transform(df[FEATURES])
        if self.model_type == "autoencoder":
            recon = self.estimator.predict(x)
            return np.mean((x - recon) ** 2, axis=1)
        return -self.estimator.score_samples(x)

    def risk(self, df: pd.DataFrame | None = None, scores: np.ndarray | None = None) -> np.ndarray:
        """Score rescaled so that baseline -> 0 and decision threshold -> 1."""
        s = self.score(df) if scores is None else scores
        span = max(self.threshold - self.baseline, 1e-12)
        return np.clip((s - self.baseline) / span, 0, None)

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        return (self.score(df) >= self.threshold).astype(int)

    def calibrate_threshold(self, scores: np.ndarray, y: np.ndarray) -> None:
        """Pick the threshold that maximises F1 on analyst-labelled validation data."""
        if y.sum() == 0:
            return
        precision, recall, thresholds = precision_recall_curve(y, scores)
        f1 = 2 * precision * recall / np.clip(precision + recall, 1e-12, None)
        best = int(np.nanargmax(f1[:-1])) if len(thresholds) else 0
        self.threshold = float(thresholds[best])

    def summary(self) -> dict:
        return {
            "model_type": self.model_type,
            "params": self.params,
            "threshold": self.threshold,
            "baseline": self.baseline,
            "train_rows": self.train_rows,
            "fit_seconds": round(self.fit_seconds, 2),
        }


def evaluate(detector: AnomalyDetector, df: pd.DataFrame) -> dict:
    """Evaluate a detector on labelled data (labels never used for training)."""
    y = df["binary_label"].to_numpy().astype(int)
    scores = detector.score(df)
    pred = (scores >= detector.threshold).astype(int)
    metrics = {
        "rows": int(len(df)),
        "anomaly_share": float(y.mean()),
        "alert_rate": float(pred.mean()),
    }
    if 0 < y.sum() < len(y):
        metrics["roc_auc"] = float(roc_auc_score(y, scores))
        metrics["pr_auc"] = float(average_precision_score(y, scores))
    else:
        metrics["roc_auc"] = float("nan")
        metrics["pr_auc"] = float("nan")
    metrics["precision"] = float(precision_score(y, pred, zero_division=0))
    metrics["recall"] = float(recall_score(y, pred, zero_division=0))
    metrics["f1"] = float(f1_score(y, pred, zero_division=0))
    k = max(1, int(0.01 * len(df)))
    top = np.argsort(-scores)[:k]
    metrics["precision_at_1pct"] = float(y[top].mean())
    return metrics


def recall_by_attack(detector: AnomalyDetector, df: pd.DataFrame) -> dict:
    pred = detector.predict(df)
    out = {}
    for label, idx in df.groupby("attack_label").groups.items():
        out[str(label)] = float(pred[df.index.get_indexer(idx)].mean())
    return out


def param_grid(grid: dict) -> list[dict]:
    keys = list(grid)
    return [dict(zip(keys, values, strict=True)) for values in itertools.product(*grid.values())]


def train_candidates(
    train: pd.DataFrame,
    valid: pd.DataFrame,
    candidates: dict,
    seed: int,
    lof_max_rows: int,
    on_result=None,
) -> list[tuple[AnomalyDetector, dict]]:
    """Grid-search every model family; return (detector, valid_metrics) pairs."""
    results = []
    y_valid = valid["binary_label"].to_numpy().astype(int)
    for model_type, grid in candidates.items():
        for params in param_grid(grid):
            data = train
            if model_type == "lof" and len(train) > lof_max_rows:
                data = train.sample(lof_max_rows, random_state=seed)
            det = AnomalyDetector(model_type=model_type, params=params, seed=seed).fit(data)
            det.calibrate_threshold(det.score(valid), y_valid)
            metrics = evaluate(det, valid)
            results.append((det, metrics))
            if on_result:
                on_result(det, metrics)
    return results
