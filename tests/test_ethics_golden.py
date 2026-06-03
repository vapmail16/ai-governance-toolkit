"""Golden fixtures for Chapter 5 ethical verdicts."""

import json
from pathlib import Path

import pytest

from governance.ethics import EthicalValidator

FIXTURES = Path(__file__).parent / "fixtures" / "ch05"


@pytest.mark.parametrize(
    "fixture_name,expected_verdict,expected_score",
    [
        ("decision_allow.json", "allow", 100),
        ("decision_review.json", "review", 40),
        ("decision_block.json", "block", 60),
    ],
)
def test_golden_ethical_verdicts(fixture_name, expected_verdict, expected_score):
    payload = json.loads((FIXTURES / fixture_name).read_text(encoding="utf-8"))
    out = EthicalValidator().evaluate(payload)
    assert out["verdict"] == expected_verdict
    assert out["score"] == expected_score
