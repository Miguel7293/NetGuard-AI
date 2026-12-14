"""Experiment - does training on more data improve the detectors?

Uses the WHOLE baseline day of UNSW-NB15 (~1.02 M flows): a fixed test split
(100k) and validation split (50k) are held out, and each model is trained on
growing subsets of the remaining pool, up to all of it. The best
hyper-parameters found by the training pipeline are reused, the threshold is
calibrated on validation, and every model is evaluated on the same test split.

Usage:  python -m pipelines.experiment_data_size [--sizes 10000 60000 ... all]
Outputs: reports/experiments/data_size.csv, data_size.json, figures/data_size.png
"""

from __future__ import annotations

import argparse
import json
import os
import pickle
import time

import pandas as pd

from netguard.config import REPORTS_DIR, load_params, path
from netguard.etl import transform
from netguard.models import AnomalyDetector, evaluate

# Best configurations selected by pipelines/train.py (see reports/training_report.json).
CONFIGS = {
    "isolation_forest": {"n_estimators": 200, "max_samples": 256, "max_features": 0.6},
    "autoencoder": {"hidden_layer_sizes": [32, 8, 32], "alpha": 0.0001, "max_iter": 60},
    "lof": {"n_neighbors": 20, "leaf_size": 30},
}
# Upper bound of training rows per family (LOF is O(n^2) and keeps the data in memory).
LIMITS = {"isolation_forest": None, "autoencoder": None, "lof": 60000}


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main(sizes: list[str]) -> None:
    params = load_params()
    seed = params["seed"]
    out = REPORTS_DIR / "experiments"
    out.mkdir(parents=True, exist_ok=True)

    log("loading the full baseline day ...")
    raw = pd.read_parquet(path(params["data"]["raw_file"]))
    day = pd.to_datetime(raw["stime"], unit="s").dt.strftime("%Y-%m-%d")
    base = raw[day == params["data"]["reference_day"]]
    del raw
    df = transform(base).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    log(f"baseline day: {len(df):,} flows, anomalies {df['binary_label'].mean():.2%}")

    test, valid, pool = df.iloc[:100_000], df.iloc[100_000:150_000], df.iloc[150_000:]
    log(f"test {len(test):,} | valid {len(valid):,} | training pool {len(pool):,}")
    y_valid = valid["binary_label"].to_numpy()

    rows = []
    sizes_n = [len(pool) if s == "all" else int(s) for s in sizes]
    for model_type, cfg in CONFIGS.items():
        for n in sizes_n:
            limit = LIMITS[model_type]
            if limit and n > limit:
                log(f"skip {model_type} n={n:,} (limit {limit:,})")
                continue
            n = min(n, len(pool))
            train = pool.iloc[:n]
            log(f"{model_type:16s} training on {n:>9,} flows ...")
            t0 = time.perf_counter()
            det = AnomalyDetector(model_type, cfg, seed=seed).fit(train)
            fit_s = time.perf_counter() - t0
            det.calibrate_threshold(det.score(valid), y_valid)
            t0 = time.perf_counter()
            m = evaluate(det, test)
            score_s = time.perf_counter() - t0
            size_mb = len(pickle.dumps(det)) / 1e6
            row = {"model_type": model_type, "train_rows": n, "fit_seconds": round(fit_s, 2),
                   "score_seconds_100k": round(score_s, 2), "model_mb": round(size_mb, 2),
                   **{k: round(v, 4) for k, v in m.items() if isinstance(v, float)}}
            rows.append(row)
            log(f"{'':16s} -> ROC-AUC {m['roc_auc']:.4f}  PR-AUC {m['pr_auc']:.4f}  F1 {m['f1']:.4f}  "
                f"fit {fit_s:.1f}s  model {size_mb:.1f} MB")
            pd.DataFrame(rows).to_csv(out / "data_size.csv", index=False)

    res = pd.DataFrame(rows)
    summary = {"baseline_rows": len(df), "test_rows": len(test), "valid_rows": len(valid),
               "pool_rows": len(pool), "cpu_count": os.cpu_count(), "results": rows}
    (out / "data_size.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    _figure(res, REPORTS_DIR / "figures" / "data_size.png")
    log("results")
    print(res[["model_type", "train_rows", "roc_auc", "pr_auc", "f1", "fit_seconds", "model_mb"]].to_string(index=False))
    log(f"saved {out / 'data_size.csv'} and reports/figures/data_size.png")


def _figure(res: pd.DataFrame, file) -> None:
    from netguard.plots import LABELS, SERIES, plt

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.3))
    for i, (mt, g) in enumerate(res.groupby("model_type", sort=False)):
        g = g.sort_values("train_rows")
        axes[0].plot(g["train_rows"], g["pr_auc"], marker="o", color=SERIES[i], label=LABELS[mt])
        axes[1].plot(g["train_rows"], g["fit_seconds"], marker="o", color=SERIES[i], label=LABELS[mt])
    for ax in axes:
        ax.set_xscale("log")
        ax.set_xlabel("training rows (log scale)")
    axes[0].set_ylabel("PR-AUC (test, 100k flows)")
    axes[0].set_title("Detection quality vs. training size")
    axes[1].set_yscale("log")
    axes[1].set_ylabel("fit time (s, log scale)")
    axes[1].set_title("Training cost vs. training size")
    axes[0].legend(fontsize=7)
    file.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(file)
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", nargs="+", default=["10000", "30000", "60000", "120000", "250000", "500000", "all"])
    main(ap.parse_args().sizes)
