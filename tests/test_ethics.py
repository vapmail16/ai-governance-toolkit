"""Tests for Chapter 5 ethical validation and oversight selection."""

from governance.compliance.requirements import EUAIActRiskTier

from pathlib import Path

import pytest

from governance.ethics import (
    CRITERIA,
    EthicalValidator,
    Oversight,
    check_confidence,
    check_fairness,
    check_no_prohibited_factors,
    oversight_metrics,
    oversight_mode,
)
from governance.ethics.review import assign_reviewer, record_review


def test_check_no_prohibited_factors():
    assert check_no_prohibited_factors({"factors_used": ["income"]}) is True
    assert check_no_prohibited_factors({"factors_used": ["income", "gender"]}) is False


def test_check_fairness_tolerance():
    assert check_fairness({"fairness_gap": 0.05}, tolerance=0.1) is True
    assert check_fairness({"fairness_gap": 0.22}, tolerance=0.1) is False


def test_ethical_validator_allow():
    v = EthicalValidator()
    out = v.evaluate({"factors_used": ["income"], "fairness_gap": 0.03, "confidence": 0.90})
    assert out["verdict"] == "allow"
    assert out["score"] == 100
    assert out["failures"] == []


def test_ethical_validator_review():
    v = EthicalValidator()
    out = v.evaluate({"factors_used": ["income"], "fairness_gap": 0.22, "confidence": 0.61})
    assert out["verdict"] == "review"
    assert set(out["failures"]) == {"fairness", "confidence"}


def test_ethical_validator_block():
    v = EthicalValidator()
    out = v.evaluate({"factors_used": ["income", "gender"], "fairness_gap": 0.02, "confidence": 0.95})
    assert out["verdict"] == "block"
    assert "no_prohibited_factors" in out["failures"]


def test_oversight_mode_high_risk():
    assert oversight_mode(EUAIActRiskTier.HIGH, "allow") == Oversight.IN_THE_LOOP


def test_oversight_mode_review_verdict():
    assert oversight_mode(EUAIActRiskTier.MINIMAL, "review") == Oversight.IN_THE_LOOP


def test_oversight_mode_limited():
    assert oversight_mode(EUAIActRiskTier.LIMITED, "allow") == Oversight.ON_THE_LOOP


def test_oversight_mode_minimal_allow_only():
    assert oversight_mode(EUAIActRiskTier.MINIMAL, "allow") == Oversight.IN_COMMAND
    assert oversight_mode(EUAIActRiskTier.MINIMAL, "unknown") == Oversight.IN_THE_LOOP


def test_oversight_mode_rejects_unknown_and_prohibited():
    import pytest
    for bad in ("high", "medium", None, EUAIActRiskTier.PROHIBITED):
        with pytest.raises(ValueError):
            oversight_mode(bad, "allow")


def test_review_record_is_immutable():
    import dataclasses
    import pytest
    from governance.ethics.review import record_review
    rec = record_review("r1", 72, "review", "risk@bank.com", "approve", "ok")
    with pytest.raises(dataclasses.FrozenInstanceError):
        rec.action = "reject"


def test_assign_reviewer_by_domain():
    roster = {"credit_scoring": "risk@bank.com", "default": "governance@bank.com"}
    assert assign_reviewer({"domain": "credit_scoring"}, roster) == "risk@bank.com"
    assert assign_reviewer({"domain": "unknown"}, roster) == "governance@bank.com"


def test_record_review_immutable_fields():
    rec = record_review("req-1", 40, "review", "alice@co.com", "approve", "Checked fairness manually")
    assert rec.request_id == "req-1"
    assert rec.action == "approve"
    assert rec.decided_at.endswith("Z") or "+" in rec.decided_at


def test_oversight_metrics():
    records = [
        record_review("a", 40, "review", "r1", "approve", "ok"),
        record_review("b", 35, "review", "r2", "override", "policy exception"),
    ]
    m = oversight_metrics(records, total_decisions=10)
    assert m["review_rate"] == 20.0
    assert m["automation_rate"] == 80.0
    assert m["override_rate"] == 50.0
    assert m["approval_rate"] == 50.0


def test_criteria_weights_sum_to_100():
    assert sum(c.weight for c in CRITERIA) == 100


def test_load_ethics_config_from_repo_yaml():
    from governance.ethics.config import load_ethics_config

    cfg = load_ethics_config(Path(__file__).resolve().parents[1] / "config" / "ethics.yaml")
    assert cfg["review_threshold"] == 80
    assert cfg["reviewer_roster"]["credit_scoring"] == "risk@bank.com"


def test_build_review_packet_includes_failures():
    from governance.ethics.transparency import build_review_packet

    evaluation = EthicalValidator().evaluate(
        {"factors_used": ["income"], "fairness_gap": 0.22, "confidence": 0.61}
    )
    packet = build_review_packet(
        {"factors_used": ["income"], "fairness_gap": 0.22, "confidence": 0.61},
        evaluation,
    )
    assert "fairness" in packet["failures"]
