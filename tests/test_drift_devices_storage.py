import pandas as pd

from netguard.devices import build_profiles, cluster_devices
from netguard.drift import drift_report
from netguard.storage import Storage


def test_no_drift_on_same_distribution(splits):
    train, valid, _ = splits
    rep = drift_report(train, valid)
    assert rep["dataset_drift"] is False
    assert rep["drift_share"] < 0.2


def test_drift_detected_on_shifted_traffic(splits):
    train, valid, _ = splits
    shifted = valid.copy()
    for col in ["sbytes", "dbytes", "dur", "sload", "dload", "spkts", "dpkts", "smeansz", "dmeansz",
                "sintpkt", "dintpkt", "src_bytes_per_pkt", "dst_bytes_per_pkt", "bytes_ratio", "ct_srv_src",
                "ct_srv_dst", "ct_dst_ltm", "ct_src_ltm"]:
        shifted[col] = shifted[col] * 20 + 50
    shifted["protocol"] = "udp"
    rep = drift_report(train, shifted)
    assert rep["dataset_drift"] is True
    assert rep["features"][0]["drift"] is True


def test_device_clustering(sample, params):
    prof = build_profiles(sample)
    assert {"flows", "share_tcp", "uniq_dst_ports"}.issubset(prof.columns)
    res = cluster_devices(prof, params["devices"]["eps"], params["devices"]["min_samples"])
    assert res["n_clusters"] >= 2
    assert len(res["devices"]) == len(prof)
    assert set(res["devices"]["cluster"]).issubset(set(range(-1, 50)))


def test_local_storage_roundtrip(tmp_path):
    st = Storage(connection_string=None, local_root=tmp_path / "store")
    st.connection_string = None
    f = tmp_path / "a.parquet"
    pd.DataFrame({"x": [1, 2]}).to_parquet(f)
    st.upload("c", "dir/a.parquet", f)
    assert st.exists("c", "dir/a.parquet")
    assert st.list("c", "dir/") == ["dir/a.parquet"]
    assert st.download("c", "dir/a.parquet", tmp_path / "b.parquet")
    assert not st.download("c", "missing", tmp_path / "x")
    assert pd.read_parquet(tmp_path / "b.parquet")["x"].tolist() == [1, 2]
