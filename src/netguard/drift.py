"""Data drift detection between the reference (training) data and new batches.

Numeric features: Population Stability Index (PSI) on reference quantile bins
plus a two-sample Kolmogorov-Smirnov test. Categorical features: PSI over the
category frequencies. A feature drifts when PSI > psi_threshold, or (numeric
features) when the KS p-value < ks_pvalue and PSI exceeds half the threshold:
with very large samples the KS test alone flags irrelevant differences.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from .etl import CATEGORICAL_FEATURES, NUMERIC_FEATURES

EPS = 1e-6


def psi_from_frequencies(ref: np.ndarray, cur: np.ndarray) -> float:
    ref = np.clip(ref, EPS, None)
    cur = np.clip(cur, EPS, None)
    return float(np.sum((cur - ref) * np.log(cur / ref)))


def numeric_psi(ref: pd.Series, cur: pd.Series, bins: int = 10) -> float:
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:  # (almost) constant feature: compare share of the mode
        mode = ref.mode().iloc[0]
        r = np.array([(ref == mode).mean(), (ref != mode).mean()])
        c = np.array([(cur == mode).mean(), (cur != mode).mean()])
        return psi_from_frequencies(r, c)
    edges[0], edges[-1] = -np.inf, np.inf
    r = np.histogram(ref, edges)[0] / len(ref)
    c = np.histogram(cur, edges)[0] / len(cur)
    return psi_from_frequencies(r, c)


def categorical_psi(ref: pd.Series, cur: pd.Series) -> float:
    cats = sorted(set(ref.unique()) | set(cur.unique()))
    r = ref.value_counts(normalize=True).reindex(cats, fill_value=0).to_numpy()
    c = cur.value_counts(normalize=True).reindex(cats, fill_value=0).to_numpy()
    return psi_from_frequencies(r, c)


def drift_report(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    psi_threshold: float = 0.25,
    ks_pvalue: float = 0.01,
    max_drift_share: float = 0.30,
) -> dict:
    features = []
    for col in NUMERIC_FEATURES:
        psi = numeric_psi(reference[col], current[col])
        ks = ks_2samp(reference[col], current[col])
        drifted = psi > psi_threshold or (ks.pvalue < ks_pvalue and psi > psi_threshold / 2)
        features.append(
            {
                "feature": col,
                "type": "numeric",
                "psi": round(psi, 4),
                "ks_stat": round(float(ks.statistic), 4),
                "ks_pvalue": float(ks.pvalue),
                "ref_mean": float(reference[col].mean()),
                "cur_mean": float(current[col].mean()),
                "drift": bool(drifted),
            }
        )
    for col in CATEGORICAL_FEATURES:
        psi = categorical_psi(reference[col], current[col])
        features.append(
            {
                "feature": col,
                "type": "categorical",
                "psi": round(psi, 4),
                "drift": bool(psi > psi_threshold),
            }
        )
    n_drift = sum(f["drift"] for f in features)
    share = n_drift / len(features)
    return {
        "reference_rows": int(len(reference)),
        "current_rows": int(len(current)),
        "n_features": len(features),
        "n_drifted": n_drift,
        "drift_share": round(share, 4),
        "max_drift_share": max_drift_share,
        "dataset_drift": bool(share > max_drift_share),
        "features": sorted(features, key=lambda f: -f["psi"]),
    }
