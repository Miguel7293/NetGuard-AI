"""Pipeline 3 - Continuous training (scheduled / on demand).

1. Sync: production bundle, MLflow DB, manifest of processed batches.
2. Ingest: new raw log batches from ``incoming/`` -> ETL (validation + features).
3. Monitor: data drift (PSI/KS) against the reference sample of the production
   model + prediction drift (alert rate) + champion quality on analyst labels.
4. Decide: retrain when drift is detected, quality falls below the floor, or forced.
5. Retrain: challenger trained on a window = reference + recent batches.
6. Compare champion vs challenger on the same hold-out; promote only if better.
7. Register in MLflow (champion alias / rejected tag), publish to storage,
   write outputs for GitHub Actions (``promoted=true`` triggers the deployment).

Usage:  python -m pipelines.retrain [--force] [--no-sync]
"""

from __future__ import annotations

import argparse
import json
import math
import os
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from netguard import plots
from netguard.config import PRODUCTION_DIR, REPORTS_DIR, load_params, path
from netguard.drift import drift_report
from netguard.etl import EtlReport, transform
from netguard.models import evaluate
from netguard.registry import REFERENCE_FILE, load_bundle, mlflow_setup, register_model, save_bundle
from netguard.storage import DATA_CONTAINER, MODELS_CONTAINER, Storage
from netguard.training import run_training

WORK = path("data/work")
MANIFEST = "state/manifest.json"


def gh_output(**kwargs) -> None:
    """Expose values to the next GitHub Actions steps."""
    out = os.getenv("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            for k, v in kwargs.items():
                fh.write(f"{k}={str(v).lower() if isinstance(v, bool) else v}\n")


def gh_summary(markdown: str) -> None:
    out = os.getenv("GITHUB_STEP_SUMMARY")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(markdown + "\n")


def _fmt(v) -> str:
    return "n/a" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.4f}"


def main(force: bool, sync: bool) -> dict:
    params = load_params()
    seed = params["seed"]
    st = Storage()
    WORK.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"storage backend: {st.backend}")

    # ---- 1. sync -------------------------------------------------------------------
    if sync:
        n = st.download_prefix(MODELS_CONTAINER, "production", PRODUCTION_DIR)
        print(f"synced production bundle ({n} files)")
        st.download(MODELS_CONTAINER, "mlflow/mlflow.db", path("mlruns/mlflow.db"))
    champion, meta = load_bundle(PRODUCTION_DIR)
    reference = pd.read_parquet(PRODUCTION_DIR / REFERENCE_FILE)
    manifest_file = WORK / "manifest.json"
    manifest = {"processed": [], "history": []}
    if st.download(DATA_CONTAINER, MANIFEST, manifest_file):
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))

    # ---- 2. ingest new batches (ETL) ---------------------------------------------
    incoming = [n for n in st.list(DATA_CONTAINER, "incoming/") if n.endswith(".parquet")]
    new = [n for n in incoming if n not in manifest["processed"]]
    print(f"incoming batches: {len(incoming)}  new: {len(new)}")
    window_names = (manifest["processed"] + new)[-max(params["training"]["window_batches"], len(new)):]
    frames, etl_reports = {}, {}
    for name in window_names:
        local = WORK / Path(name).name
        st.download(DATA_CONTAINER, name, local)
        rep = EtlReport()
        frames[name] = transform(pd.read_parquet(local), rep)
        etl_reports[name] = rep.as_dict()

    result = {
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "champion_version": meta.get("model_version"),
        "new_batches": new,
        "etl": {k: v for k, v in etl_reports.items() if k in new},
        "retrained": False,
        "promoted": False,
    }
    if not new and not force:
        print("no new data - nothing to do")
        result["decision"] = "no new data"
        _finish(st, result, manifest, new, sync)
        return result

    current = pd.concat([frames[n] for n in new], ignore_index=True) if new else pd.concat(frames.values())

    # ---- 3. monitoring --------------------------------------------------------------
    dp = params["drift"]
    drift = drift_report(reference, current, dp["psi_threshold"], dp["ks_pvalue"], dp["max_drift_share"])
    champ_current = evaluate(champion, current)
    result["drift"] = {k: v for k, v in drift.items() if k != "features"}
    result["drift"]["top_features"] = drift["features"][:8]
    result["champion_on_new_data"] = champ_current
    expected_rate = meta.get("test_metrics", {}).get("alert_rate", 0.01)
    rate_ratio = champ_current["alert_rate"] / max(expected_rate, 1e-6)
    prediction_drift = rate_ratio > dp["max_alert_rate_ratio"]
    result["prediction_drift"] = {"expected_alert_rate": expected_rate, "current_alert_rate":
                                  champ_current["alert_rate"], "ratio": round(rate_ratio, 2),
                                  "detected": bool(prediction_drift)}
    plots.drift_figure(drift, REPORTS_DIR / "figures" / "drift_report.png")
    (REPORTS_DIR / "drift_report.json").write_text(json.dumps(drift, indent=2), encoding="utf-8")
    print(f"drift: {drift['n_drifted']}/{drift['n_features']} features ({drift['drift_share']:.0%}) "
          f"dataset_drift={drift['dataset_drift']}")
    print(f"champion on new data: pr_auc={_fmt(champ_current['pr_auc'])} alert_rate={champ_current['alert_rate']:.3f}"
          f" (expected {expected_rate:.3f}, x{rate_ratio:.1f}) prediction_drift={prediction_drift}")

    mlflow = mlflow_setup()
    with mlflow.start_run(run_name="monitoring", tags={"pipeline": "retrain", "stage": "monitoring"}):
        mlflow.log_metrics({"drift_share": drift["drift_share"], "n_drifted": drift["n_drifted"],
                            "alert_rate_ratio": rate_ratio,
                            "new_rows": len(current), "champion_alert_rate": champ_current["alert_rate"],
                            **({"champion_pr_auc": champ_current["pr_auc"]}
                               if not math.isnan(champ_current["pr_auc"]) else {})})
        mlflow.log_dict(drift, "drift_report.json")

    # ---- 4. decide --------------------------------------------------------------------
    pp = params["promotion"]
    low_quality = not math.isnan(champ_current["pr_auc"]) and champ_current["pr_auc"] < pp["min_metric"]
    reasons = [r for r, cond in [("data drift", drift["dataset_drift"]), ("prediction drift", prediction_drift),
                                  ("low quality", low_quality),
                                  ("forced", force)] if cond]
    result["decision"] = "retrain: " + ", ".join(reasons) if reasons else "keep champion (no drift)"
    print("decision:", result["decision"])
    if not reasons:
        _finish(st, result, manifest, new, sync)
        return result

    # ---- 5. retrain on window: reference + recent batches -------------------------------
    processed = path(params["data"]["processed_dir"])
    ref = {}
    for split in ("train", "valid", "test"):
        f = processed / f"reference_{split}.parquet"
        if not f.exists():
            st.download(DATA_CONTAINER, f"reference/reference_{split}.parquet", f)
        ref[split] = pd.read_parquet(f)
    recent = pd.concat([frames[n] for n in window_names], ignore_index=True).sample(frac=1.0, random_state=seed)
    n = len(recent)
    new_train, new_valid, new_test = recent.iloc[:int(.6 * n)], recent.iloc[int(.6 * n):int(.8 * n)], recent.iloc[int(.8 * n):]
    # Self-cleaning window (label-free): flows the current champion raised as alerts are
    # under investigation and are excluded, so attacks do not pollute the "normal" baseline.
    flagged = champion.risk(new_train) >= 1.0
    result["training_window"] = {"new_rows": int(len(new_train)), "excluded_alerts": int(flagged.sum())}
    print(f"training window: excluded {int(flagged.sum()):,} of {len(new_train):,} recent flows flagged by champion")
    new_train = new_train.loc[~flagged]
    train = pd.concat([ref["train"].sample(min(20000, len(ref["train"])), random_state=seed), new_train])
    valid = pd.concat([ref["valid"].sample(min(8000, len(ref["valid"])), random_state=seed), new_valid])
    test = pd.concat([ref["test"].sample(min(8000, len(ref["test"])), random_state=seed), new_test],
                     ignore_index=True)

    print(f"retraining on {len(train):,} rows (window: {len(window_names)} batches + reference) ...")
    res = run_training(train, valid, test, params, mlflow, run_name="retraining",
                       tags={"pipeline": "retrain", "trigger": ";".join(reasons)})
    challenger = res["detector"]
    result["retrained"] = True

    # ---- 6. champion vs challenger on the same hold-out --------------------------------
    champ_m = evaluate(champion, test)
    chall_m = res["test_metrics"]
    metric = pp["metric"]
    promote = (chall_m[metric] >= champ_m[metric] + pp["min_improvement"]) and chall_m[metric] >= pp["min_metric"]
    result.update({"champion_holdout": champ_m, "challenger_holdout": chall_m,
                   "challenger": challenger.summary(), "promoted": bool(promote)})
    print(f"holdout {metric}: champion={champ_m[metric]:.4f} challenger={chall_m[metric]:.4f} -> "
          f"{'PROMOTE' if promote else 'REJECT'}")

    # ---- 7. register / publish ----------------------------------------------------------------
    version = register_model(mlflow, res["run_id"], promoted=promote,
                             metrics={f"holdout_{metric}": round(chall_m[metric], 4),
                                      f"champion_holdout_{metric}": round(champ_m[metric], 4)})
    result["challenger_version"] = version
    if promote:
        new_meta = {
            **{k: meta[k] for k in ("model_name", "devices") if k in meta},
            "model_version": version, "mlflow_run_id": res["run_id"], **challenger.summary(),
            "valid_metrics": res["valid_metrics"], "test_metrics": chall_m,
            "recall_by_attack": res["recall_by_attack"], "previous_version": meta.get("model_version"),
            "trained_on": f"reference + {len(window_names)} recent batches", "trigger": ";".join(reasons),
        }
        save_bundle(challenger, new_meta, PRODUCTION_DIR, reference=train.sample(min(20000, len(train)),
                                                                                   random_state=seed))
        if sync:
            st.upload_dir(MODELS_CONTAINER, "production", PRODUCTION_DIR)
            st.upload_dir(MODELS_CONTAINER, f"versions/v{version}", PRODUCTION_DIR)
        print(f"model v{version} promoted to production")
    _finish(st, result, manifest, new, sync)
    return result


def _finish(st: Storage, result: dict, manifest: dict, new: list[str], sync: bool = True) -> None:
    manifest["processed"] = manifest["processed"] + new
    manifest["history"] = (manifest.get("history", []) + [
        {k: result.get(k) for k in ("timestamp", "decision", "retrained", "promoted", "new_batches",
                                    "champion_version", "challenger_version")}])[-50:]
    (WORK / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    report = REPORTS_DIR / "retrain_report.json"
    report.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    if sync:
        st.upload(DATA_CONTAINER, MANIFEST, WORK / "manifest.json")
        st.upload(MODELS_CONTAINER, f"reports/retrain_{result['timestamp'].replace(':', '')}.json", report)
        if path("mlruns/mlflow.db").exists():
            st.upload(MODELS_CONTAINER, "mlflow/mlflow.db", path("mlruns/mlflow.db"))
    gh_output(promoted=result["promoted"], retrained=result["retrained"],
              model_version=result.get("challenger_version") if result["promoted"] else result["champion_version"])
    d = result.get("drift", {})
    gh_summary("\n".join([
        "## NetGuard AI - continuous training report",
        f"- **New batches:** {len(result['new_batches'])}",
        f"- **Data drift:** {d.get('n_drifted', 'n/a')}/{d.get('n_features', 'n/a')} features "
        f"(share {d.get('drift_share', 'n/a')}, dataset drift = {d.get('dataset_drift', 'n/a')})",
        f"- **Prediction drift (alert rate ratio):** {result.get('prediction_drift', {}).get('ratio', 'n/a')}",
        f"- **Decision:** {result['decision']}",
        f"- **Champion holdout:** {_fmt(result.get('champion_holdout', {}).get('pr_auc'))}  |  "
        f"**Challenger holdout:** {_fmt(result.get('challenger_holdout', {}).get('pr_auc'))}",
        f"- **Promoted:** {result['promoted']}",
    ]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="retrain even without drift")
    ap.add_argument("--no-sync", action="store_true", help="use local production bundle, do not publish")
    a = ap.parse_args()
    main(a.force, not a.no_sync)
