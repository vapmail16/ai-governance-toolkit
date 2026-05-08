"""CLI smoke: monitoring script with bundled Chapter 3 fixtures."""

import json
import subprocess
import sys
from pathlib import Path


def test_run_monitoring_assessment_label_counts_only(tmp_path):
    root = Path(__file__).resolve().parents[1]
    out = tmp_path / "mon.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(root / "scripts" / "run_monitoring_assessment.py"),
            "--model-config",
            str(root / "models" / "config.json"),
            "--label-counts-json",
            str(root / "data" / "ch03_label_counts.json"),
            "--output-report",
            str(out),
        ],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert "label_drift_chi2" in payload
    assert payload["label_drift_chi2"] > 0


def test_run_monitoring_assessment_demo_csv_psi(tmp_path):
    root = Path(__file__).resolve().parents[1]
    out = tmp_path / "mon2.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(root / "scripts" / "run_monitoring_assessment.py"),
            "--model-config",
            str(root / "models" / "config.json"),
            "--baseline-features",
            str(root / "data" / "ch03_baseline_features.csv"),
            "--current-features",
            str(root / "data" / "ch03_current_features.csv"),
            "--feature-column",
            "score",
            "--evidently-json",
            str(root / "data" / "ch03_drift_metrics.json"),
            "--output-report",
            str(out),
        ],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload.get("current_input_psi") is not None
