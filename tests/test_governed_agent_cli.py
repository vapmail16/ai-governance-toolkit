"""Tests for Chapter 7 governed agent CLI."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_run_governed_agent_cli(tmp_path):
    out = tmp_path / "agent.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "run_governed_agent.py"),
            "--query",
            "What is my current loan balance?",
            "--output-json",
            str(out),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["run_compliant"] is True
    assert "balance" in payload["response"].lower()
