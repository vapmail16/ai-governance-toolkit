"""Regression: Chapter 3 risk report snapshot for a passing medium-risk fixture."""

import json
from pathlib import Path

from governance.default_checks import build_default_engine
from governance.schema import GovernanceMetadata


def test_medium_fixture_matches_committed_golden():
    root = Path(__file__).resolve().parents[1]
    raw = json.loads((root / "tests/fixtures/ch03/metadata_medium_pass.json").read_text(encoding="utf-8"))
    golden = json.loads((root / "tests/fixtures/ch03/golden_risk_report_medium.json").read_text(encoding="utf-8"))
    meta = GovernanceMetadata(**raw)
    got = build_default_engine().evaluate(meta)
    got["model_id"] = meta.model_id
    got["model_name"] = meta.model_name
    assert got == golden
