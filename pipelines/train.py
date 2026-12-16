"""Pipeline 2 - Initial training (version 1 of the production model).

Trains Isolation Forest, LOF and Autoencoder candidates on the reference period,
tunes their hyper-parameters on the validation split, evaluates the champion on
the test split, tunes DBSCAN for device grouping, logs everything to MLflow,
registers the model and publishes the production bundle to storage.

Usage:  python -m pipelines.train [--upload]
"""

from __future__ import annotations

import argparse
import json

import pandas as pd

from netguard import plots
from netguard.config import PRODUCTION_DIR, REPORTS_DIR, load_params, path
from netguard.devices import build_profiles, cluster_devices
from netguard.registry import mlflow_setup, register_model, save_bundle
from netguard.storage import DATA_CONTAINER, MODELS_CONTAINER, Storage
from netguard.training import run_training


def main(upload: bool) -> None:
    params = load_params()
    st = Storage()
    processed = path(params["data"]["processed_dir"])
    for split in ("train", "valid", "test"):
        f = processed / f"reference_{split}.parquet"
        if not f.exists():
            st.download(DATA_CONTAINER, f"reference/reference_{split}.parquet", f)
    train = pd.read_parquet(processed / "reference_train.parquet")
    valid = pd.read_parquet(processed / "reference_valid.parquet")
    test = pd.read_parquet(processed / "reference_test.parquet")

    mlflow = mlflow_setup()
    print("training candidates ...")
    res = run_training(train, valid, test, params, mlflow, run_name="initial-training",
                       tags={"trigger": "initial", "pipeline": "train"})
    det = res["detector"]
    print(f"champion: {det.model_type} {det.params}")
    print("test metrics:", json.dumps(res["test_metrics"], indent=2))

    # ---- device grouping (DBSCAN) on the whole reference period ----------------
    full = pd.concat([train, valid, test], ignore_index=True)
    full["risk"] = det.risk(full)
    dev = cluster_devices(build_profiles(full), params["devices"]["eps"], params["devices"]["min_samples"])
    print(f"DBSCAN eps={dev['eps']} min_samples={dev['min_samples']} clusters={dev['n_clusters']} "
          f"silhouette={dev['silhouette']:.3f} ARI={dev['ari_vs_roles']:.3f}")

    version = register_model(mlflow, res["run_id"], promoted=True,
                             metrics={"test_pr_auc": round(res["test_metrics"]["pr_auc"], 4)})
    metadata = {
        "model_name": "netguard-anomaly-detector",
        "model_version": version,
        "mlflow_run_id": res["run_id"],
        **det.summary(),
        "valid_metrics": res["valid_metrics"],
        "test_metrics": res["test_metrics"],
        "recall_by_attack": res["recall_by_attack"],
        "devices": {k: dev[k] for k in ("eps", "min_samples", "n_clusters", "silhouette", "noise_share", "ari_vs_roles")},
        "trained_on": "reference period " + params["data"]["reference_day"],
        "trigger": "initial",
    }
    reference = train.sample(min(20000, len(train)), random_state=params["seed"])
    save_bundle(det, metadata, PRODUCTION_DIR, reference=reference)

    # ---- reports & figures (also used in the technical report) ----------------
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    res["leaderboard"].to_csv(REPORTS_DIR / "leaderboard.csv", index=False)
    (REPORTS_DIR / "training_report.json").write_text(json.dumps(
        {**metadata, "family_test": res["family_test"],
         "family_params": {t: d.params for t, d in res["family_best"].items()}},
        indent=2, default=str), encoding="utf-8")
    dev["devices"].to_csv(REPORTS_DIR / "devices.csv", index=False)
    plots.training_figures(res, test, dev, REPORTS_DIR / "figures")

    if upload:
        st.upload_dir(MODELS_CONTAINER, "production", PRODUCTION_DIR)
        st.upload_dir(MODELS_CONTAINER, f"versions/v{version}", PRODUCTION_DIR)  # version history
        st.upload(MODELS_CONTAINER, "mlflow/mlflow.db", path("mlruns/mlflow.db"))
        st.upload(MODELS_CONTAINER, "reports/training_report.json", REPORTS_DIR / "training_report.json")
        print(f"production model v{version} published to {st.backend} storage")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--upload", action="store_true")
    main(ap.parse_args().upload)
