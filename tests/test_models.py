import numpy as np
import pytest

from netguard.models import AnomalyDetector, evaluate, param_grid

PARAMS = {
    "isolation_forest": {"n_estimators": 50, "max_samples": 256},
    "lof": {"n_neighbors": 20},
    "autoencoder": {"hidden_layer_sizes": [16, 4, 16], "max_iter": 20},
}


@pytest.mark.parametrize("model_type", list(PARAMS))
def test_every_model_family_fits_and_scores(model_type, splits):
    train, _, test = splits
    det = AnomalyDetector(model_type, PARAMS[model_type]).fit(train)
    scores = det.score(test)
    assert scores.shape == (len(test),)
    assert np.isfinite(scores).all()
    risk = det.risk(scores=scores)
    assert (risk >= 0).all()
    # risk 1.0 corresponds exactly to the decision threshold
    assert np.array_equal(risk >= 1.0, scores >= det.threshold)


def test_quality_gate_isolation_forest(detector, splits):
    """Model quality gate used in CI: must beat random ranking by a wide margin."""
    m = evaluate(detector, splits[2])
    assert m["roc_auc"] > 0.85
    assert m["pr_auc"] > 3 * m["anomaly_share"]
    assert 0 < m["alert_rate"] < 0.5


def test_threshold_calibration_maximises_f1(splits):
    train, valid, _ = splits
    det = AnomalyDetector("isolation_forest", PARAMS["isolation_forest"]).fit(train)
    default_f1 = evaluate(det, valid)["f1"]
    det.calibrate_threshold(det.score(valid), valid["binary_label"].to_numpy())
    assert evaluate(det, valid)["f1"] >= default_f1


def test_param_grid_expands_cartesian_product():
    grid = param_grid({"a": [1, 2], "b": ["x", "y", "z"]})
    assert len(grid) == 6
    assert {"a": 2, "b": "z"} in grid
