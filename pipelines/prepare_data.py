"""Pipeline 1 - Data preparation (Extract -> Transform -> Load).

* Extract the raw UNSW-NB15 flow records.
* Reference period (baseline day): sample, run the ETL and split train/valid/test.
* Incoming period: split by hour into RAW batches that simulate new production
  logs (the retraining pipeline runs the ETL on them). Batches go to ``staging/``; ``scripts/simulate_traffic.py`` releases
  them into ``incoming/`` one by one, as if a sensor delivered them.
* Small fixtures for unit tests and the dashboard demo.

Usage:  python -m pipelines.prepare_data [--upload]
"""

from __future__ import annotations

import argparse
import json

import pandas as pd

from netguard.config import load_params, path
from netguard.etl import EtlReport, transform
from netguard.storage import DATA_CONTAINER, Storage


def main(upload: bool) -> None:
    p = load_params()
    d, seed = p["data"], p["seed"]
    raw = pd.read_parquet(path(d["raw_file"]))
    raw["day"] = pd.to_datetime(raw["stime"], unit="s").dt.strftime("%Y-%m-%d")
    print(f"raw rows: {len(raw):,}")

    processed = path(d["processed_dir"])
    batches_dir = path(d["batches_dir"])
    processed.mkdir(parents=True, exist_ok=True)
    batches_dir.mkdir(parents=True, exist_ok=True)

    # ---- reference period ---------------------------------------------------
    ref_raw = raw[raw["day"] == d["reference_day"]]
    ref_raw = ref_raw.sample(min(d["reference_rows"], len(ref_raw)), random_state=seed)
    rep = EtlReport()
    ref = transform(ref_raw.drop(columns="day"), rep).sample(frac=1.0, random_state=seed)
    n = len(ref)
    n_train, n_valid = int(n * d["split"]["train"]), int(n * d["split"]["valid"])
    splits = {
        "train": ref.iloc[:n_train],
        "valid": ref.iloc[n_train:n_train + n_valid],
        "test": ref.iloc[n_train + n_valid:],
    }
    summary = {"etl": rep.as_dict(), "splits": {}}
    for name, part in splits.items():
        part.reset_index(drop=True).to_parquet(processed / f"reference_{name}.parquet", index=False)
        summary["splits"][name] = {"rows": len(part), "anomaly_share": round(float(part["binary_label"].mean()), 4)}
        print(f"reference_{name}: {len(part):,} rows, anomalies {part['binary_label'].mean():.2%}")

    # ---- incoming period: hourly batches -------------------------------------
    inc = raw[raw["day"] == d["incoming_day"]].copy()
    inc["hour"] = pd.to_datetime(inc["stime"], unit="s").dt.hour
    summary["batches"] = {}
    for i, (hour, part) in enumerate(sorted(inc.groupby("hour"), key=lambda t: t[0]), start=1):
        part = part.sample(min(d["batch_rows"], len(part)), random_state=seed)
        batch = part.drop(columns=["day", "hour"])
        name = f"batch_{i:02d}.parquet"
        batch.to_parquet(batches_dir / name, index=False)
        summary["batches"][name] = {
            "hour_utc": int(hour), "rows": len(batch),
            "anomaly_share": round(float(batch["binary_label"].mean()), 4),
        }
    print(f"incoming batches: {len(summary['batches'])}")

    # ---- fixtures -----------------------------------------------------------------
    sample_dir = path("data/sample")
    sample_dir.mkdir(parents=True, exist_ok=True)
    fixture = pd.concat(
        [splits["train"].sample(3000, random_state=seed),
         transform(pd.read_parquet(batches_dir / "batch_04.parquet")).sample(1000, random_state=seed)]
    )
    fixture.reset_index(drop=True).to_parquet(path(d["sample_file"]), index=False)
    # Raw (un-processed) export used by the dashboard demo and the upload example.
    demo = inc[inc["hour"] == 3].sample(3000, random_state=seed)
    demo.drop(columns=["day", "hour"]).to_csv(sample_dir / "demo_traffic.csv", index=False)

    (processed / "prepare_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    if upload:
        st = Storage()
        for name in splits:
            st.upload(DATA_CONTAINER, f"reference/reference_{name}.parquet", processed / f"reference_{name}.parquet")
        for f in sorted(batches_dir.glob("batch_*.parquet")):
            st.upload(DATA_CONTAINER, f"staging/{f.name}", f)
        st.upload(DATA_CONTAINER, "reference/prepare_summary.json", processed / "prepare_summary.json")
        print(f"uploaded to {st.backend} storage")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--upload", action="store_true", help="load outputs into blob storage")
    main(ap.parse_args().upload)
