"""Integration test of the continuous-training pipeline on local storage.

Simulates the production loop: a champion is in production, new raw log
batches arrive in ``incoming/``, the pipeline detects drift, retrains,
compares champion vs challenger, registers the result in MLflow and records
the processed batches in the manifest.
"""

import copy
import json
import shutil

import pytest

import pipelines.retrain as retrain
from netguard.storage import DATA_CONTAINER, MODELS_CONTAINER, Storage

FAST_GRID = {"isolation_forest": {"n_estimators": [50], "max_samples": [256], "max_features": [0.6]}}


@pytest.fixture
def env(tmp_path, monkeypatch, params, bundle_dir, raw_demo, splits):
    store = tmp_path / "storage"
    monkeypatch.setenv("NETGUARD_LOCAL_STORAGE", str(store))
    monkeypatch.delenv("AZURE_STORAGE_CONNECTION_STRING", raising=False)
    monkeypatch.setenv("MLFLOW_TRACKING_URI", f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}")
    monkeypatch.setenv("MLFLOW_ARTIFACT_LOCATION", (tmp_path / "artifacts").as_uri())

    p = copy.deepcopy(params)
    p["training"]["candidates"] = FAST_GRID
    p["promotion"]["min_metric"] = 0.0
    monkeypatch.setattr(retrain, "load_params", lambda: p)
    monkeypatch.setattr(retrain, "PRODUCTION_DIR", tmp_path / "production")
    monkeypatch.setattr(retrain, "REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(retrain, "WORK", tmp_path / "work")
    monkeypatch.setattr(retrain, "path", lambda rel: tmp_path / rel)

    st = Storage()
    shutil.copytree(bundle_dir, tmp_path / "bundle")
    st.upload_dir(MODELS_CONTAINER, "production", tmp_path / "bundle")
    train, valid, test = splits
    for name, part in {"train": train, "valid": valid, "test": test}.items():
        f = tmp_path / f"reference_{name}.parquet"
        part.to_parquet(f)
        st.upload(DATA_CONTAINER, f"reference/reference_{name}.parquet", f)
    batch = tmp_path / "batch_01.parquet"
    raw_demo.to_parquet(batch)
    st.upload(DATA_CONTAINER, "incoming/batch_01.parquet", batch)
    return st, tmp_path


def test_retrain_cycle_end_to_end(env, monkeypatch):
    st, tmp = env
    out_file = tmp / "gh_output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out_file))

    result = retrain.main(force=True, sync=True)

    assert result["new_batches"] == ["incoming/batch_01.parquet"]
    assert "drift" in result and "prediction_drift" in result
    assert result["retrained"] is True
    assert "challenger_holdout" in result and "champion_holdout" in result
    assert result["promoted"] == (result["challenger_holdout"]["pr_auc"] >= result["champion_holdout"]["pr_auc"])
    # manifest updated -> the same batch is not processed twice
    manifest = json.loads((tmp / "work" / "manifest.json").read_text())
    assert manifest["processed"] == ["incoming/batch_01.parquet"]
    assert st.exists(DATA_CONTAINER, "state/manifest.json")
    # outputs consumed by GitHub Actions
    assert "promoted=" in out_file.read_text()
    assert (tmp / "reports" / "figures" / "drift_report.png").exists()


def test_second_run_without_new_data_is_a_noop(env):
    retrain.main(force=False, sync=True)
    result = retrain.main(force=False, sync=True)
    assert result["decision"] == "no new data"
    assert result["retrained"] is False


def test_etl_report_is_recorded(env):
    result = retrain.main(force=False, sync=True)
    etl = result["etl"]["incoming/batch_01.parquet"]
    assert etl["rows_in"] == 3000
    assert 0 < etl["rows_out"] <= etl["rows_in"]
