"""NetGuard AI - REST API and web dashboard (FastAPI)."""

from __future__ import annotations

import io
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from netguard import __version__
from netguard.config import PRODUCTION_DIR, ROOT, load_params
from netguard.etl import SchemaError
from netguard.inference import analyze, score_flows
from netguard.registry import load_bundle

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("netguard")

APP_DIR = Path(__file__).parent
MODEL_DIR = Path(os.getenv("MODEL_DIR", PRODUCTION_DIR))
DEMO_FILE = Path(os.getenv("DEMO_FILE", ROOT / "data" / "sample" / "demo_traffic.csv"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "25"))

@asynccontextmanager
async def lifespan(_: FastAPI):
    _load()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="NetGuard AI",
    version=__version__,
    description="Unsupervised anomaly detection for computer networks: scores network flows, "
                "raises alerts and groups devices by communication pattern.",
)
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
templates = Jinja2Templates(directory=APP_DIR / "templates")

STATE: dict = {"started": time.time(), "requests": 0, "flows_scored": 0, "alerts": 0}


def _load() -> None:
    STATE["params"] = load_params()
    STATE["detector"], STATE["metadata"] = load_bundle(MODEL_DIR)
    log.info("model v%s (%s) loaded from %s", STATE["metadata"].get("model_version"),
             STATE["metadata"].get("model_type"), MODEL_DIR)
    if DEMO_FILE.exists():
        STATE["latest"] = analyze(pd.read_csv(DEMO_FILE), STATE["detector"], STATE["params"])
        STATE["latest"]["source"] = f"demo: {DEMO_FILE.name}"


@app.middleware("http")
async def count_requests(request: Request, call_next):
    STATE["requests"] += 1
    return await call_next(request)


# ------------------------------------------------------------------- schemas ---
class Flow(BaseModel):
    """One network flow. Unknown counters default to 0."""

    source_ip: str = "unknown"
    destination_ip: str = "unknown"
    destination_port: int = 0
    protocol: str = Field("tcp", examples=["tcp"])
    state: str = Field("FIN", examples=["FIN"])
    service: str = Field("-", examples=["http"])
    dur: float = 0.0
    sbytes: int = 0
    dbytes: int = 0
    spkts: int = 0
    dpkts: int = 0
    sload: float = 0.0
    dload: float = 0.0
    smeansz: float = 0.0
    dmeansz: float = 0.0
    sintpkt: float = 0.0
    dintpkt: float = 0.0
    tcprtt: float = 0.0
    synack: float = 0.0
    ackdat: float = 0.0
    ct_srv_src: int = 0
    ct_srv_dst: int = 0
    ct_dst_ltm: int = 0
    ct_src_ltm: int = 0
    ct_src_dport_ltm: int = 0
    ct_dst_sport_ltm: int = 0
    ct_dst_src_ltm: int = 0

    model_config = {"extra": "allow"}


class Prediction(BaseModel):
    anomaly_score: float
    risk: float
    is_anomaly: bool
    severity: str
    model_version: str | None


# ------------------------------------------------------------------- routes ----
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard(request: Request):
    return templates.TemplateResponse(request, "index.html", {"version": __version__})


@app.get("/api/health", tags=["operations"])
def health():
    ok = "detector" in STATE
    return {"status": "ok" if ok else "loading", "model_version": STATE.get("metadata", {}).get("model_version"),
            "app_version": __version__}


@app.get("/api/model", tags=["operations"])
def model_info():
    return STATE["metadata"]


@app.get("/api/metrics", tags=["operations"])
def metrics():
    return {k: STATE[k] for k in ("requests", "flows_scored", "alerts")} | {
        "uptime_seconds": int(time.time() - STATE["started"])}


@app.post("/api/predict", response_model=list[Prediction], tags=["inference"])
def predict(flows: list[Flow]):
    """Score one or more flows in real time."""
    if not flows:
        raise HTTPException(422, "empty list of flows")
    df = pd.DataFrame([f.model_dump() for f in flows])
    scored = score_flows(df, STATE["detector"], STATE["params"]["alerts"]["severity"])
    STATE["flows_scored"] += len(scored)
    STATE["alerts"] += int(scored["is_anomaly"].sum())
    version = STATE["metadata"].get("model_version")
    return [Prediction(anomaly_score=float(r.anomaly_score), risk=round(float(r.risk), 4),
                       is_anomaly=bool(r.is_anomaly), severity=r.severity, model_version=version)
            for r in scored.itertuples()]


@app.post("/api/analyze", tags=["inference"])
async def analyze_file(file: UploadFile = File(...)):
    """Analyze a CSV/Parquet export of network flows (alerts, statistics, device groups)."""
    raw = await file.read()
    if len(raw) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"file larger than {MAX_UPLOAD_MB} MB")
    try:
        if file.filename and file.filename.endswith(".parquet"):
            df = pd.read_parquet(io.BytesIO(raw))
        else:
            df = pd.read_csv(io.BytesIO(raw), low_memory=False)
        result = analyze(df, STATE["detector"], STATE["params"])
    except SchemaError as exc:
        raise HTTPException(422, str(exc)) from exc
    except (ValueError, pd.errors.ParserError) as exc:
        raise HTTPException(400, f"could not parse file: {exc}") from exc
    result["source"] = file.filename
    STATE["flows_scored"] += result["summary"]["flows"]
    STATE["alerts"] += result["summary"]["alerts"]
    STATE["latest"] = result
    log.info("analyzed %s: %d flows, %d alerts", file.filename, result["summary"]["flows"],
             result["summary"]["alerts"])
    return result


@app.get("/api/sample", tags=["inference"])
def sample_file():
    """Download a sample raw flow log (UNSW-NB15 format) to try /api/analyze."""
    if not DEMO_FILE.exists():
        raise HTTPException(404, "sample file not available")
    return FileResponse(DEMO_FILE, media_type="text/csv", filename="netguard_sample_flows.csv")


@app.get("/api/dashboard", tags=["inference"])
def latest():
    """Latest analysis shown in the dashboard (demo traffic until a file is uploaded)."""
    if "latest" not in STATE:
        raise HTTPException(404, "no analysis available yet")
    meta = STATE["metadata"]
    return STATE["latest"] | {"model": {"version": meta.get("model_version"), "type": meta.get("model_type"),
                                        "trained_on": meta.get("trained_on"), "saved_at": meta.get("saved_at"),
                                        "test_metrics": {k: v for k, v in meta.get("test_metrics", {}).items()
                                                         if isinstance(v, int | float) and not np.isnan(v)}}}
