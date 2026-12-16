"""The demo files shipped in data/sample/demo/ must stay valid for the analyzer."""

from __future__ import annotations

import pandas as pd
import pytest

from netguard.config import path
from netguard.etl import transform
from netguard.inference import analyze

DEMO_DIR = path("data/sample/demo")
FILES = sorted(DEMO_DIR.glob("*.csv"))


def test_demo_files_present():
    assert len(FILES) == 4


@pytest.mark.parametrize("csv", FILES, ids=lambda p: p.name)
def test_demo_file_passes_etl(csv):
    df = pd.read_csv(csv)
    out = transform(df)
    assert len(out) == len(df) > 0


@pytest.mark.parametrize("csv", FILES, ids=lambda p: p.name)
def test_demo_file_analysis(csv, detector, params):
    df = pd.read_csv(csv)
    result = analyze(df, detector, params)
    summary = result["summary"]
    assert summary["flows"] == len(df)
    if "binary_label" in df.columns:
        assert summary["labelled"]["attacks"] == int(df["binary_label"].sum())
    else:
        assert summary.get("labelled") is None
