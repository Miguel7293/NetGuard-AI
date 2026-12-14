"""Static figures for training / drift reports (used in the technical report)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.metrics import precision_recall_curve  # noqa: E402

# Validated categorical palette (fixed order) + chart chrome.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"
CRITICAL = "#dc3c3d"
LABELS = {"isolation_forest": "Isolation Forest", "lof": "LOF", "autoencoder": "Autoencoder"}
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*"]

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "font.size": 9,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "axes.titlesize": 10, "axes.titleweight": "bold", "axes.grid": True, "axes.axisbelow": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
    "lines.linewidth": 2,
})


def _save(fig, out: Path, name: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / name)
    plt.close(fig)


def training_figures(res: dict, test, dev: dict, out: Path) -> None:
    out = Path(out)
    families = list(res["family_test"])
    y = test["binary_label"].to_numpy()

    # 1. model comparison on the test split (grouped bars, one color per model)
    metrics = ["roc_auc", "pr_auc", "f1", "precision", "recall"]
    fig, ax = plt.subplots(figsize=(7, 3.2))
    w = 0.8 / len(families)
    for i, fam in enumerate(families):
        vals = [res["family_test"][fam][m] for m in metrics]
        xs = np.arange(len(metrics)) + (i - (len(families) - 1) / 2) * w
        bars = ax.bar(xs, vals, w * 0.92, color=SERIES[i], label=LABELS[fam])
        for b, v in zip(bars, vals, strict=True):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.01, f"{v:.2f}", ha="center", fontsize=6.5, color=INK2)
    ax.set_xticks(np.arange(len(metrics)), ["ROC-AUC", "PR-AUC", "F1", "Precision", "Recall"])
    ax.set_ylim(0, 1.08)
    ax.grid(axis="x", visible=False)
    ax.set_title("Best configuration per model family - test split")
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    _save(fig, out, "model_comparison.png")

    # 2. precision-recall curves
    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    for i, fam in enumerate(families):
        det = res["family_best"][fam]
        p, r, _ = precision_recall_curve(y, det.score(test))
        ax.plot(r, p, color=SERIES[i], label=f"{LABELS[fam]} (AP={res['family_test'][fam]['pr_auc']:.2f})")
    ax.axhline(y.mean(), color=INK2, lw=1, ls="--")
    ax.text(0.02, y.mean() + 0.02, f"random ({y.mean():.1%} anomalies)", color=INK2, fontsize=7)
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("Precision-recall curves - test split")
    ax.legend(loc="lower left", fontsize=7)
    _save(fig, out, "pr_curves.png")

    # 3. risk distribution of the champion: normal vs attack traffic
    det = res["detector"]
    risk = det.risk(test)
    fig, ax = plt.subplots(figsize=(5.6, 3.2))
    bins = np.logspace(-3, np.log10(max(risk.max(), 10) + 1), 50)
    ax.hist(risk[y == 0] + 1e-3, bins=bins, color=SERIES[0], alpha=0.85, label="normal flows", density=True)
    ax.hist(risk[y == 1] + 1e-3, bins=bins, color=SERIES[1], alpha=0.75, label="attack flows", density=True)
    ax.axvline(1.0, color=INK, lw=1.2, ls="--")
    ax.text(1.05, ax.get_ylim()[1] * 0.9, "alert threshold", fontsize=7, color=INK)
    ax.set_xscale("log")
    ax.set_xlabel("risk score (threshold = 1)")
    ax.set_ylabel("density")
    ax.set_title(f"Champion ({LABELS[det.model_type]}) risk score distribution")
    ax.legend(fontsize=7)
    _save(fig, out, "risk_distribution.png")

    # 4. detection rate per attack category
    rec = {k: v for k, v in sorted(res["recall_by_attack"].items(), key=lambda t: -t[1])}
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    names = list(rec)
    colors = [SERIES[0] if n == "normal" else SERIES[1] for n in names]
    bars = ax.barh(names, list(rec.values()), color=colors, height=0.6)
    for b, v in zip(bars, rec.values(), strict=True):
        ax.text(v + 0.01, b.get_y() + b.get_height() / 2, f"{v:.0%}", va="center", fontsize=7, color=INK2)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.12)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("share of flows flagged as anomalous (test split)")
    ax.set_title("Alert rate per traffic category (normal = false alarms)")
    _save(fig, out, "recall_by_attack.png")

    # 5. device clusters (DBSCAN) in PCA space
    devices_figure(dev, out / "device_clusters.png")


def devices_figure(dev: dict, file: Path) -> None:
    d = dev["devices"]
    fig, ax = plt.subplots(figsize=(5.8, 3.8))
    clusters = sorted(set(d["cluster"]))
    for i, c in enumerate(cl for cl in clusters if cl != -1):
        sub = d[d["cluster"] == c]
        ax.scatter(sub["pc1"], sub["pc2"], s=70, color=SERIES[i % len(SERIES)], marker=MARKERS[i % len(MARKERS)],
                   edgecolor="white", linewidth=1.5, label=f"cluster {c} (n={len(sub)})", zorder=3)
    noise = d[d["cluster"] == -1]
    if len(noise):
        ax.scatter(noise["pc1"], noise["pc2"], s=80, facecolor="none", edgecolor=CRITICAL, linewidth=1.6,
                   marker="X", label=f"outlier devices (n={len(noise)})", zorder=3)
    # label one representative point per known role
    for role, sub in d.groupby("role"):
        r = sub.iloc[0]
        ax.annotate(role, (r["pc1"], r["pc2"]), xytext=(6, 6), textcoords="offset points", fontsize=7, color=INK2)
    ax.set_xlabel("PC1")
    ax.set_ylabel("PC2")
    ax.set_title(f"Device groups (DBSCAN eps={dev['eps']}, min_samples={dev['min_samples']})")
    ax.legend(fontsize=7, loc="best")
    _save(fig, Path(file).parent, Path(file).name)


def drift_figure(report: dict, file: Path, top: int = 15) -> None:
    feats = report["features"][:top]
    fig, ax = plt.subplots(figsize=(5.8, 3.6))
    names = [f["feature"] for f in feats][::-1]
    vals = [f["psi"] for f in feats][::-1]
    colors = [SERIES[1] if f["drift"] else SERIES[0] for f in feats][::-1]
    ax.barh(names, vals, color=colors, height=0.6)
    thr = 0.25
    ax.axvline(thr, color=INK, lw=1, ls="--")
    ax.text(thr * 1.05, -0.9, "PSI 0.25", fontsize=7, color=INK)
    ax.set_xscale("symlog", linthresh=0.1)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("PSI (orange = drifted feature)")
    ax.set_title(f"Data drift - {report['n_drifted']}/{report['n_features']} features drifted "
                 f"({report['drift_share']:.0%})")
    _save(fig, Path(file).parent, Path(file).name)
