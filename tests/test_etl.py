import pandas as pd
import pytest

from netguard.etl import FEATURES, EtlReport, SchemaError, transform


def test_transform_produces_model_features(raw_demo):
    out = transform(raw_demo)
    assert set(FEATURES).issubset(out.columns)
    assert len(out) == len(raw_demo)
    assert out[FEATURES[:10]].isna().sum().sum() == 0


def test_missing_required_columns_raise():
    with pytest.raises(SchemaError):
        transform(pd.DataFrame({"sbytes": [1], "dbytes": [2]}))


def test_invalid_and_duplicate_records_are_dropped(raw_demo):
    df = raw_demo.head(10).copy()
    df.loc[0, "sbytes"] = -5                      # impossible counter
    df = pd.concat([df, df.iloc[[3]]])            # duplicated flow_id
    rep = EtlReport()
    out = transform(df, rep)
    assert rep.dropped_invalid == 1
    assert rep.dropped_duplicates == 1
    assert len(out) == 9


def test_unknown_categories_and_optional_counters():
    df = pd.DataFrame({"protocol": ["quic"], "state": ["FIN"], "service": [None], "sbytes": [100],
                       "dbytes": [0], "spkts": [1], "dpkts": [0], "dur": [0.1], "destination_port": [60000]})
    rep = EtlReport()
    out = transform(df, rep)
    assert out.loc[0, "protocol"] == "other"
    assert out.loc[0, "service"] == "-"
    assert out.loc[0, "dport_class"] == "dynamic"
    assert "ct_srv_src" in rep.filled_columns
    assert out.loc[0, "bytes_ratio"] == 100.0
