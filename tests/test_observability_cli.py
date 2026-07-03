"""Tests for Chapter 6 observability CLI."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_observability_assessment_cli_with_ch03_csv(tmp_path):
    out = tmp_path / "obs.json"
    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "observability_assessment.py"),
        "--baseline-csv",
        str(ROOT / "data" / "ch03_baseline_features.csv"),
        "--current-csv",
        str(ROOT / "data" / "ch03_current_features.csv"),
        "--feature-column",
        "score",
        "--accuracy",
        "0.85",
        "--latencies",
        "0.1,0.12,0.09",
        "--output-json",
        str(out),
    ]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)
    assert proc.returncode in (0, 1), proc.stderr
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert "psi" in payload["snapshot"]
    assert "alerts" in payload
