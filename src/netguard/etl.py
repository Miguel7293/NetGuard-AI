"""Extract / transform pipeline for network flow logs.

Input: flow records exported by a flow meter (Argus / Bro-Zeek style, the format
of UNSW-NB15). The ETL validates the schema, coerces types, fills missing values
and derives the engineered features consumed by every model.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

# Identification columns: kept for reporting/device profiling, never fed to models.
ID_COLUMNS = ["flow_id", "source_ip", "source_port", "destination_ip", "destination_port", "stime"]

# Label columns: only used to evaluate (analyst feedback), never to train.
LABEL_COLUMNS = ["attack_label", "binary_label"]

RAW_NUMERIC = [
    "dur", "sbytes", "dbytes", "sloss", "dloss", "sload", "dload", "spkts", "dpkts",
    "swin", "dwin", "smeansz", "dmeansz", "trans_depth", "res_bdy_len", "sjit", "djit",
    "sintpkt", "dintpkt", "tcprtt", "synack", "ackdat", "is_sm_ips_ports",
    "ct_flw_http_mthd", "is_ftp_login", "ct_ftp_cmd", "ct_srv_src", "ct_srv_dst",
    "ct_dst_ltm", "ct_src_ltm", "ct_src_dport_ltm", "ct_dst_sport_ltm", "ct_dst_src_ltm",
]
# Excluded on purpose: sttl, dttl, ct_state_ttl (testbed artefacts of UNSW-NB15 that
# leak the label), stcpb/dtcpb (random TCP sequence numbers), ltime (redundant).

RAW_CATEGORICAL = ["protocol", "state", "service"]

DERIVED_NUMERIC = ["bytes_ratio", "pkts_ratio", "src_bytes_per_pkt", "dst_bytes_per_pkt"]
DERIVED_CATEGORICAL = ["dport_class"]

NUMERIC_FEATURES = RAW_NUMERIC + DERIVED_NUMERIC
CATEGORICAL_FEATURES = RAW_CATEGORICAL + DERIVED_CATEGORICAL
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

CATEGORY_LEVELS = {
    "protocol": ["tcp", "udp", "arp", "unas", "ospf", "icmp", "sctp"],
    "state": ["FIN", "CON", "INT", "REQ", "RST", "ECO", "CLO"],
    "service": ["-", "dns", "http", "ftp-data", "smtp", "ssh", "ftp", "pop3", "ssl", "snmp"],
    "dport_class": ["well_known", "registered", "dynamic", "none"],
}

REQUIRED_COLUMNS = RAW_CATEGORICAL + ["sbytes", "dbytes", "spkts", "dpkts", "dur"]


class SchemaError(ValueError):
    """Raised when an input file does not contain the minimum flow columns."""


@dataclass
class EtlReport:
    rows_in: int = 0
    rows_out: int = 0
    dropped_duplicates: int = 0
    dropped_invalid: int = 0
    filled_columns: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return self.__dict__.copy()


def _dport_class(port: pd.Series) -> pd.Series:
    p = pd.to_numeric(port, errors="coerce")
    out = np.select(
        [p.isna() | (p <= 0), p < 1024, p < 49152],
        ["none", "well_known", "registered"],
        default="dynamic",
    )
    return pd.Series(out, index=port.index)


def _normalize_category(series: pd.Series, levels: list[str]) -> pd.Series:
    s = series.astype("string").fillna("-").str.strip()
    s = s.replace({"": "-", "None": "-", "nan": "-"})
    return s.where(s.isin(levels), "other").astype(str)


def transform(df: pd.DataFrame, report: EtlReport | None = None) -> pd.DataFrame:
    """Clean raw flow records and add engineered features.

    The function is deterministic and stateless, so it is reused unchanged by
    training, batch ingestion and the online API.
    """
    report = report if report is not None else EtlReport()
    report.rows_in = len(df)
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise SchemaError(f"Missing required flow columns: {missing}")

    for col in RAW_NUMERIC:
        if col not in df.columns:
            df[col] = 0
            report.filled_columns.append(col)
        df[col] = pd.to_numeric(df[col], errors="coerce").astype(float)

    # Negative counters or durations are physically impossible -> invalid record.
    invalid = (df[["dur", "sbytes", "dbytes", "spkts", "dpkts"]] < 0).any(axis=1)
    report.dropped_invalid = int(invalid.sum())
    df = df.loc[~invalid]

    df[RAW_NUMERIC] = df[RAW_NUMERIC].fillna(0.0)

    if "flow_id" in df.columns:
        before = len(df)
        df = df.drop_duplicates(subset="flow_id")
        report.dropped_duplicates = before - len(df)

    for col in RAW_CATEGORICAL:
        df[col] = _normalize_category(df[col], CATEGORY_LEVELS[col])
    df["dport_class"] = _dport_class(df.get("destination_port", pd.Series(0, index=df.index)))

    df["bytes_ratio"] = df["sbytes"] / (df["dbytes"] + 1.0)
    df["pkts_ratio"] = df["spkts"] / (df["dpkts"] + 1.0)
    df["src_bytes_per_pkt"] = df["sbytes"] / (df["spkts"] + 1.0)
    df["dst_bytes_per_pkt"] = df["dbytes"] / (df["dpkts"] + 1.0)

    for col in ID_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan if col != "source_ip" and col != "destination_ip" else "unknown"
    keep = ID_COLUMNS + FEATURES + [c for c in LABEL_COLUMNS if c in df.columns]
    df = df[keep].reset_index(drop=True)
    report.rows_out = len(df)
    return df


def read_flows(path) -> pd.DataFrame:
    """Extract step: read CSV or Parquet flow logs."""
    path = str(path)
    if path.endswith(".parquet"):
        return pd.read_parquet(path)
    return pd.read_csv(path, low_memory=False)
