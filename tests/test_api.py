import importlib
import io

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client(bundle_dir):
    mp = pytest.MonkeyPatch()
    mp.setenv("MODEL_DIR", str(bundle_dir))
    import app.main as main

    importlib.reload(main)
    with TestClient(main.app) as c:
        yield c
    mp.undo()


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["model_version"] == "test"


def test_dashboard_page_and_demo_analysis(client):
    assert client.get("/").status_code == 200
    d = client.get("/api/dashboard").json()
    assert d["summary"]["flows"] == 3000
    assert d["summary"]["alerts"] > 0
    assert d["devices"]["n_clusters"] >= 1


def test_predict_single_and_batch(client):
    normal = {"protocol": "udp", "service": "dns", "state": "CON", "dur": 0.001, "sbytes": 132,
              "dbytes": 164, "spkts": 2, "dpkts": 2, "destination_port": 53}
    r = client.post("/api/predict", json=[normal, normal | {"sbytes": 5_000_000, "spkts": 4000, "dbytes": 0,
                                                           "dpkts": 0, "state": "INT"}])
    assert r.status_code == 200
    out = r.json()
    assert len(out) == 2
    assert {"risk", "is_anomaly", "severity", "model_version"} <= set(out[0])
    assert out[1]["risk"] > out[0]["risk"]


def test_predict_rejects_empty_list(client):
    assert client.post("/api/predict", json=[]).status_code == 422


def test_analyze_upload(client, raw_demo):
    buf = io.StringIO()
    raw_demo.head(500).to_csv(buf, index=False)
    r = client.post("/api/analyze", files={"file": ("flows.csv", buf.getvalue(), "text/csv")})
    assert r.status_code == 200
    body = r.json()
    assert body["summary"]["flows"] == 500
    assert "labelled" in body["summary"]
    assert client.get("/api/metrics").json()["flows_scored"] >= 500


def test_analyze_rejects_wrong_schema(client):
    r = client.post("/api/analyze", files={"file": ("bad.csv", "a,b\n1,2\n", "text/csv")})
    assert r.status_code == 422
