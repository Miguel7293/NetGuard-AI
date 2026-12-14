"""Online inference: score flows, raise alerts, profile devices, build statistics."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .devices import build_profiles, cluster_devices
from .etl import transform
from .models import AnomalyDetector

SEVERITY_ORDER = ["normal", "medium", "high", "critical"]


def severity(risk: np.ndarray, levels: dict) -> np.ndarray:
    return np.select(
        [risk >= levels["critical"], risk >= levels["high"], risk >= levels["medium"]],
        ["critical", "high", "medium"],
        default="normal",
    )


def score_flows(df_raw: pd.DataFrame, detector: AnomalyDetector, levels: dict) -> pd.DataFrame:
    df = transform(df_raw)
    df["anomaly_score"] = detector.score(df)
    df["risk"] = detector.risk(scores=df["anomaly_score"].to_numpy())
    df["severity"] = severity(df["risk"].to_numpy(), levels)
    df["is_anomaly"] = df["risk"] >= 1.0
    return df


def _round(v, n=4):
    return None if v is None or (isinstance(v, float) and np.isnan(v)) else round(float(v), n)


def analyze(df_raw: pd.DataFrame, detector: AnomalyDetector, params: dict, max_alerts: int = 100) -> dict:
    """Full analysis of a log file, as consumed by the dashboard."""
    df = score_flows(df_raw, detector, params["alerts"]["severity"])
    n = len(df)

    # ---- timeline (5-minute buckets) ---------------------------------------------
    timeline = []
    if df["stime"].notna().any():
        t = pd.to_datetime(df["stime"], unit="s", errors="coerce")
        bucket = t.dt.floor("5min")
        g = df.groupby(bucket)["is_anomaly"].agg(["size", "sum"])
        timeline = [{"time": k.strftime("%Y-%m-%d %H:%M"), "flows": int(v["size"]),
                     "anomalies": int(v["sum"])} for k, v in g.iterrows()]

    # ---- breakdowns ------------------------------------------------------------------
    def breakdown(col: str) -> list[dict]:
        g = df.groupby(col)["is_anomaly"].agg(["size", "sum"]).sort_values("size", ascending=False).head(10)
        return [{"name": str(k), "flows": int(v["size"]), "anomalies": int(v["sum"])} for k, v in g.iterrows()]

    sev_counts = df["severity"].value_counts()
    alerts = df[df["is_anomaly"]].sort_values("risk", ascending=False).head(max_alerts)
    alert_cols = ["flow_id", "stime", "source_ip", "source_port", "destination_ip", "destination_port",
                  "protocol", "service", "state", "sbytes", "dbytes", "dur", "risk", "severity"]
    alerts_out = alerts[alert_cols].copy()
    alerts_out["time"] = pd.to_datetime(alerts_out["stime"], unit="s", errors="coerce").dt.strftime("%H:%M:%S")
    alerts_out = alerts_out.drop(columns="stime").replace({np.nan: None})

    # ---- devices (DBSCAN) --------------------------------------------------------------
    devices = {"n_clusters": 0, "items": []}
    prof = build_profiles(df, min_flows=3)
    if len(prof) >= 3:
        dv = cluster_devices(prof, params["devices"]["eps"], params["devices"]["min_samples"])
        items = dv["devices"][["source_ip", "flows", "uniq_dst_ips", "uniq_dst_ports", "anomaly_rate",
                               "cluster", "pc1", "pc2"]]
        devices = {
            "n_clusters": dv["n_clusters"], "eps": dv["eps"], "min_samples": dv["min_samples"],
            "silhouette": _round(dv["silhouette"]), "noise_share": _round(dv["noise_share"]),
            "items": [{k: (_round(v) if isinstance(v, float) else (int(v) if isinstance(v, np.integer) else v))
                       for k, v in r.items()} for r in items.to_dict("records")],
        }

    summary = {
        "flows": n,
        "alerts": int(df["is_anomaly"].sum()),
        "alert_rate": _round(df["is_anomaly"].mean() if n else 0.0),
        "devices": int(df["source_ip"].nunique()),
        "destinations": int(df["destination_ip"].nunique()),
        "bytes_total": int(df["sbytes"].sum() + df["dbytes"].sum()),
        "severity": {s: int(sev_counts.get(s, 0)) for s in SEVERITY_ORDER},
        "outlier_devices": sum(1 for d in devices["items"] if d["cluster"] == -1),
    }
    # When the file carries analyst labels, report how good the alerts were.
    if "binary_label" in df.columns and df["binary_label"].notna().all():
        y = df["binary_label"].astype(int)
        tp = int((df["is_anomaly"] & (y == 1)).sum())
        summary["labelled"] = {
            "attacks": int(y.sum()),
            "detected": tp,
            "precision": _round(tp / max(int(df["is_anomaly"].sum()), 1)),
            "recall": _round(tp / max(int(y.sum()), 1)),
        }
    return {
        "summary": summary,
        "timeline": timeline,
        "by_protocol": breakdown("protocol"),
        "by_service": breakdown("service"),
        "alerts": alerts_out.to_dict("records"),
        "devices": devices,
    }
