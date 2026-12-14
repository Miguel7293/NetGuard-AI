"""Model persistence and MLflow tracking / model registry."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

import joblib

from .config import MLRUNS_DIR, MODEL_NAME
from .models import AnomalyDetector

DETECTOR_FILE = "detector.joblib"
METADATA_FILE = "metadata.json"
REFERENCE_FILE = "reference_sample.parquet"


def save_bundle(detector: AnomalyDetector, metadata: dict, directory: Path, reference=None) -> None:
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    joblib.dump(detector, directory / DETECTOR_FILE, compress=3)
    if reference is not None:
        reference.to_parquet(directory / REFERENCE_FILE, index=False)
    metadata = {**metadata, "saved_at": datetime.now(UTC).isoformat(timespec="seconds")}
    (directory / METADATA_FILE).write_text(json.dumps(metadata, indent=2, default=str), encoding="utf-8")


def load_bundle(directory: Path) -> tuple[AnomalyDetector, dict]:
    directory = Path(directory)
    detector = joblib.load(directory / DETECTOR_FILE)
    metadata = json.loads((directory / METADATA_FILE).read_text(encoding="utf-8"))
    return detector, metadata


# ---------------------------------------------------------------- MLflow ---
def artifact_location() -> str:
    """Where MLflow stores run artifacts.

    In the cloud the artifacts live in Azure Blob Storage (wasbs://), so any
    machine (laptop or GitHub runner) that syncs the tracking DB can read them.
    """
    if os.getenv("MLFLOW_ARTIFACT_LOCATION"):
        return os.environ["MLFLOW_ARTIFACT_LOCATION"]
    conn = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
    parts = dict(p.split("=", 1) for p in conn.split(";") if "=" in p)
    if "AccountName" in parts:
        from .storage import MODELS_CONTAINER

        return f"wasbs://{MODELS_CONTAINER}@{parts['AccountName']}.blob.core.windows.net/mlflow-artifacts"
    return (MLRUNS_DIR / "artifacts").resolve().as_uri()


def mlflow_setup(experiment: str = "netguard-ai"):
    import mlflow

    uri = os.getenv("MLFLOW_TRACKING_URI")
    if not uri:
        MLRUNS_DIR.mkdir(parents=True, exist_ok=True)
        uri = f"sqlite:///{(MLRUNS_DIR / 'mlflow.db').as_posix()}"
    mlflow.set_tracking_uri(uri)
    if mlflow.get_experiment_by_name(experiment) is None:
        mlflow.create_experiment(experiment, artifact_location=artifact_location())
    mlflow.set_experiment(experiment)
    return mlflow


def register_model(mlflow, run_id: str, promoted: bool, metrics: dict) -> str:
    """Register the run's ``bundle`` artifact as a new model version.

    The promoted version receives the alias ``champion`` (the one in production);
    rejected challengers are kept in the registry, tagged for traceability.
    """
    from mlflow.tracking import MlflowClient

    client = MlflowClient()
    version = mlflow.register_model(f"runs:/{run_id}/bundle", MODEL_NAME)
    client.set_model_version_tag(MODEL_NAME, version.version, "status", "champion" if promoted else "rejected")
    for k, v in metrics.items():
        client.set_model_version_tag(MODEL_NAME, version.version, k, str(v))
    if promoted:
        client.set_registered_model_alias(MODEL_NAME, "champion", version.version)
    return str(version.version)
