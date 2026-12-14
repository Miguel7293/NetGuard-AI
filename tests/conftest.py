"""Shared fixtures: small labelled sample and a quickly trained detector bundle."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from netguard.config import load_params, path
from netguard.models import AnomalyDetector, evaluate
from netguard.registry import save_bundle

SAMPLE = path("data/sample/sample_flows.parquet")
DEMO = path("data/sample/demo_traffic.csv")


@pytest.fixture(scope="session")
def params() -> dict:
    return load_params()


@pytest.fixture(scope="session")
def sample() -> pd.DataFrame:
    """4,000 processed flows (3,000 baseline + 1,000 from an attack-heavy hour)."""
    return pd.read_parquet(SAMPLE)


@pytest.fixture(scope="session")
def raw_demo() -> pd.DataFrame:
    return pd.read_csv(DEMO)


@pytest.fixture(scope="session")
def splits(sample):
    s = sample.sample(frac=1.0, random_state=0).reset_index(drop=True)
    n = len(s)
    return s.iloc[: int(n * .6)], s.iloc[int(n * .6): int(n * .8)], s.iloc[int(n * .8):].reset_index(drop=True)


@pytest.fixture(scope="session")
def detector(splits) -> AnomalyDetector:
    train, valid, _ = splits
    det = AnomalyDetector("isolation_forest", {"n_estimators": 100, "max_samples": 256, "max_features": 0.6})
    det.fit(train)
    det.calibrate_threshold(det.score(valid), valid["binary_label"].to_numpy())
    return det


@pytest.fixture(scope="session")
def bundle_dir(tmp_path_factory, detector, splits) -> Path:
    d = tmp_path_factory.mktemp("bundle")
    _, _, test = splits
    meta = {"model_version": "test", **detector.summary(), "test_metrics": evaluate(detector, test)}
    save_bundle(detector, meta, d, reference=splits[0])
    return d
