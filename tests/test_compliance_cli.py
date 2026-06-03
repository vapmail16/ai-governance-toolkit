"""CLI smoke test for compliance_assessment.py."""

import json
import subprocess
import sys
from pathlib import Path


def test_compliance_cli_with_fixture_metadata(tmp_path):
    root = Path(__file__).resolve().parents[1]
    meta_path = root / "tests/fixtures/ch03/metadata_medium_pass.json"
    out_json = tmp_path / "c.json"
    out_md = tmp_path / "c.md"
    proc = subprocess.run(
        [
            sys.executable,
            str(root / "scripts/compliance_assessment.py"),
            "--metadata-json",
            str(meta_path),
            "--output-json",
            str(out_json),
            "--output-report",
            str(out_md),
        ],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert "compliance_score" in payload
    assert "tier" in payload
    assert out_md.read_text(encoding="utf-8").startswith("# Compliance audit report")
