"""Project paths and configuration loading."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml

# joblib/loky cannot count physical cores on some Windows hosts (no wmic): avoid the warning.
os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))

ROOT = Path(os.getenv("NETGUARD_ROOT", Path(__file__).resolve().parents[2]))
PARAMS_FILE = ROOT / "params.yaml"
MODELS_DIR = ROOT / "models"
PRODUCTION_DIR = MODELS_DIR / "production"
CANDIDATE_DIR = MODELS_DIR / "candidate"
REPORTS_DIR = ROOT / "reports"
MLRUNS_DIR = ROOT / "mlruns"

MODEL_NAME = "netguard-anomaly-detector"


@lru_cache(maxsize=1)
def load_params() -> dict:
    with open(PARAMS_FILE, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def path(rel: str) -> Path:
    """Resolve a path from params.yaml relative to the project root."""
    return ROOT / rel
