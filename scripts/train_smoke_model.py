"""Train a small model from the committed sample (CI smoke tests only).

CI must build and test the Docker image without access to Azure, so it uses a
quick Isolation Forest trained on data/sample/sample_flows.parquet.
"""

import pandas as pd

from netguard.config import PRODUCTION_DIR, path
from netguard.models import AnomalyDetector, evaluate
from netguard.registry import save_bundle

df = pd.read_parquet(path("data/sample/sample_flows.parquet")).sample(frac=1.0, random_state=0)
train, test = df.iloc[:3000], df.iloc[3000:]
det = AnomalyDetector("isolation_forest", {"n_estimators": 100, "max_samples": 256, "max_features": 0.6}).fit(train)
det.calibrate_threshold(det.score(test), test["binary_label"].to_numpy())
save_bundle(det, {"model_version": "ci-smoke", **det.summary(), "test_metrics": evaluate(det, test)},
            PRODUCTION_DIR, reference=train)
print("smoke model saved to", PRODUCTION_DIR)
