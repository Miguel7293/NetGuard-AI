"""Shared training routine used by the initial training and the retraining pipeline."""

from __future__ import annotations

import json
import math
import tempfile
from pathlib import Path

import pandas as pd

from .models import AnomalyDetector, evaluate, recall_by_attack, train_candidates
from .registry import save_bundle


def _clean(metrics: dict) -> dict:
    return {k: v for k, v in metrics.items() if isinstance(v, int | float) and not math.isnan(v)}


def run_training(
    train: pd.DataFrame,
    valid: pd.DataFrame,
    test: pd.DataFrame,
    params: dict,
    mlflow=None,
    run_name: str = "training",
    tags: dict | None = None,
) -> dict:
    """Grid-search all model families, pick the best by validation metric.

    Every candidate is logged as a nested MLflow run; the parent run stores the
    champion bundle under the artifact path ``bundle``.
    """
    tp = params["training"]
    seed = params["seed"]
    metric = tp["selection_metric"]
    if len(train) > tp["max_train_rows"]:
        train = train.sample(tp["max_train_rows"], random_state=seed)

    parent = mlflow.start_run(run_name=run_name, tags=tags or {}) if mlflow else None
    leaderboard = []

    def log_candidate(det: AnomalyDetector, m: dict) -> None:
        row = {"model_type": det.model_type, "params": json.dumps(det.params), **m,
               "fit_seconds": round(det.fit_seconds, 2)}
        leaderboard.append(row)
        print(f"  {det.model_type:16s} {det.params} -> {metric}={m[metric]:.4f} f1={m['f1']:.4f}")
        if mlflow:
            with mlflow.start_run(run_name=f"{det.model_type}", nested=True):
                mlflow.log_params({"model_type": det.model_type, **{k: str(v) for k, v in det.params.items()}})
                mlflow.log_metrics({f"valid_{k}": v for k, v in _clean(m).items()})
                mlflow.log_metric("fit_seconds", det.fit_seconds)

    try:
        results = train_candidates(train, valid, tp["candidates"], seed, tp["lof_max_rows"], log_candidate)
        best_det, best_valid = max(results, key=lambda r: r[1][metric])
        test_metrics = evaluate(best_det, test)
        per_attack = recall_by_attack(best_det, test)
        # Best configuration of each family on the test set (for the report).
        family_best = {}
        for det, m in results:
            if det.model_type not in family_best or m[metric] > family_best[det.model_type][1][metric]:
                family_best[det.model_type] = (det, m)
        family_test = {t: evaluate(d, test) for t, (d, _) in family_best.items()}

        out = {
            "detector": best_det,
            "valid_metrics": best_valid,
            "test_metrics": test_metrics,
            "recall_by_attack": per_attack,
            "leaderboard": pd.DataFrame(leaderboard),
            "family_test": family_test,
            "family_best": {t: d for t, (d, _) in family_best.items()},
            "train_rows": len(train),
            "run_id": parent.info.run_id if parent else None,
        }
        if mlflow:
            mlflow.log_params({"champion_type": best_det.model_type,
                               **{f"champion_{k}": str(v) for k, v in best_det.params.items()},
                               "train_rows": len(train), "valid_rows": len(valid), "test_rows": len(test)})
            mlflow.log_metrics({f"valid_{k}": v for k, v in _clean(best_valid).items()})
            mlflow.log_metrics({f"test_{k}": v for k, v in _clean(test_metrics).items()})
            with tempfile.TemporaryDirectory() as tmp:
                bundle = Path(tmp) / "bundle"
                save_bundle(best_det, {"model_type": best_det.model_type}, bundle)
                mlflow.log_artifacts(str(bundle), artifact_path="bundle")
                lb = Path(tmp) / "leaderboard.csv"
                out["leaderboard"].to_csv(lb, index=False)
                mlflow.log_artifact(str(lb))
                mlflow.log_dict(per_attack, "recall_by_attack.json")
        return out
    finally:
        if mlflow:
            mlflow.end_run()
