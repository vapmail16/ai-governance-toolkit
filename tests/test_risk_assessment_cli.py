"""Smoke test for risk assessment CLI."""

import json
import subprocess
import sys
from pathlib import Path


def test_risk_assessment_cli_passes_on_sample_config(tmp_path):
    repo_root = Path(__file__).resolve().parents[1]
    report_path = tmp_path / "out.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(repo_root / "scripts" / "risk_assessment.py"),
            "--model-config",
            str(repo_root / "models" / "config.json"),
            "--output",
            str(report_path),
            "--enforce-gate",
        ],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["risk_score"] >= 80
    assert payload["critical_failures"] == []
