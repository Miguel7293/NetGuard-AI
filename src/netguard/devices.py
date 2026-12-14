"""Device profiling and clustering with DBSCAN.

Every host (source IP) is summarised by its communication pattern. DBSCAN groups
hosts that behave alike; hosts labelled as noise (-1) do not fit any group and
are reported as outlier devices.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

PROFILE_FEATURES = [
    "flows", "log_bytes_out", "log_bytes_in", "mean_dur", "uniq_dst_ips", "uniq_dst_ports",
    "share_tcp", "share_udp", "share_other_proto", "share_dns", "share_http",
    "share_ftp", "share_smtp", "share_ssh", "share_int", "share_con", "share_req",
    "share_dynamic_port", "mean_src_pkt_size",
]


def build_profiles(df: pd.DataFrame, min_flows: int = 5) -> pd.DataFrame:
    g = df.groupby("source_ip")
    prof = pd.DataFrame(
        {
            "flows": g.size(),
            "log_bytes_out": np.log1p(g["sbytes"].sum()),
            "log_bytes_in": np.log1p(g["dbytes"].sum()),
            "mean_dur": g["dur"].mean(),
            "uniq_dst_ips": g["destination_ip"].nunique(),
            "uniq_dst_ports": g["destination_port"].nunique(),
            "mean_src_pkt_size": g["src_bytes_per_pkt"].mean(),
        }
    )

    def share(mask: pd.Series) -> pd.Series:
        return mask.groupby(df["source_ip"]).mean()

    prof["share_tcp"] = share(df["protocol"] == "tcp")
    prof["share_udp"] = share(df["protocol"] == "udp")
    prof["share_other_proto"] = share(~df["protocol"].isin(["tcp", "udp"]))
    prof["share_dns"] = share(df["service"] == "dns")
    prof["share_http"] = share(df["service"] == "http")
    prof["share_ftp"] = share(df["service"].isin(["ftp", "ftp-data"]))
    prof["share_smtp"] = share(df["service"] == "smtp")
    prof["share_ssh"] = share(df["service"] == "ssh")
    prof["share_int"] = share(df["state"] == "INT")
    prof["share_con"] = share(df["state"] == "CON")
    prof["share_req"] = share(df["state"] == "REQ")
    prof["share_dynamic_port"] = share(df["dport_class"] == "dynamic")
    if "risk" in df.columns:
        prof["anomaly_rate"] = share(df["risk"] >= 1.0)
    prof = prof[prof["flows"] >= min_flows].copy()
    prof["log_flows"] = np.log1p(prof["flows"])
    return prof


def _matrix(prof: pd.DataFrame) -> np.ndarray:
    cols = ["log_flows"] + [c for c in PROFILE_FEATURES if c != "flows"]
    return StandardScaler().fit_transform(prof[cols].fillna(0.0))


def subnet_role(ip: str) -> str:
    """Known roles in the UNSW-NB15 testbed, used only to validate the clusters."""
    ip = str(ip)
    if ip.startswith("175.45.176."):
        return "attacker hosts"
    if ip.startswith("59.166.0."):
        return "client hosts"
    if ip.startswith("149.171.126."):
        return "servers"
    if ip.startswith("10.40."):
        return "internal infra"
    return "other"


def cluster_devices(prof: pd.DataFrame, eps_grid, min_samples_grid) -> dict:
    """Tune DBSCAN (eps, min_samples) by silhouette and cluster the hosts."""
    x = _matrix(prof)
    best = None
    for eps in eps_grid:
        for ms in min_samples_grid:
            labels = DBSCAN(eps=eps, min_samples=ms).fit_predict(x)
            core = labels != -1
            n_clusters = len(set(labels[core]))
            if n_clusters < 2 or core.sum() <= n_clusters:
                continue
            sil = silhouette_score(x[core], labels[core])
            noise = float((~core).mean())
            score = sil - 0.5 * max(0.0, noise - 0.2)  # penalise excessive noise
            if best is None or score > best["score"]:
                best = {"eps": eps, "min_samples": ms, "labels": labels,
                        "silhouette": float(sil), "noise_share": noise, "score": score}
    if best is None:  # degenerate data: single group
        best = {"eps": None, "min_samples": None, "labels": np.zeros(len(prof), int),
                "silhouette": float("nan"), "noise_share": 0.0, "score": 0.0}

    coords = PCA(n_components=2, random_state=0).fit_transform(x) if len(prof) >= 2 else np.zeros((len(prof), 2))
    roles = [subnet_role(ip) for ip in prof.index]
    out = prof.copy()
    out["cluster"] = best["labels"]
    out["role"] = roles
    out["pc1"], out["pc2"] = coords[:, 0], coords[:, 1]
    ari = adjusted_rand_score(roles, best["labels"]) if len(set(roles)) > 1 else float("nan")
    return {
        "eps": best["eps"],
        "min_samples": best["min_samples"],
        "silhouette": best["silhouette"],
        "noise_share": best["noise_share"],
        "n_clusters": int(len(set(best["labels"])) - (1 if -1 in best["labels"] else 0)),
        "ari_vs_roles": float(ari),
        "devices": out.reset_index().rename(columns={"index": "source_ip"}),
    }
