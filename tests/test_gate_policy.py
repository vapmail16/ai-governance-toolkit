"""YAML gate policy loading and tier resolution."""

from pathlib import Path

import pytest

from governance.gate_policy import GateLimits, load_gate_policy, resolve_gate_limits
from governance.schema import GovernanceMetadata, RiskTier


def test_load_sample_policy():
    path = Path(__file__).resolve().parents[1] / "config" / "governance_gate.yaml"
    p = load_gate_policy(path)
    assert "defaults" in p and "tier_overrides" in p


def test_resolve_critical_stricter():
    path = Path(__file__).resolve().parents[1] / "config" / "governance_gate.yaml"
    policy = load_gate_policy(path)
    meta = GovernanceMetadata(
        model_id="x",
        model_name="x",
        owner="o@c.com",
        business_unit="BU",
        risk_tier=RiskTier.CRITICAL,
        description="y" * 60,
        training_data_sources=["t"],
        audit_trail=["a"],
        human_oversight_required=True,
        fairness_results={"ok": True},
        monitoring_plan_documented=True,
        held_out_accuracy=0.9,
    )
    lim = resolve_gate_limits(policy, meta)
    assert isinstance(lim, GateLimits)
    assert lim.min_score == 90.0
    assert lim.review_score == 75.0
    assert lim.max_failed_checks == 0
    assert lim.max_label_chi2 == 30.0


def test_resolve_medium_inherits_null_chi2_cap():
    path = Path(__file__).resolve().parents[1] / "config" / "governance_gate.yaml"
    policy = load_gate_policy(path)
    meta = GovernanceMetadata(
        model_id="x",
        model_name="x",
        owner="o@c.com",
        business_unit="BU",
        risk_tier=RiskTier.MEDIUM,
        description="y" * 60,
        training_data_sources=["t"],
        audit_trail=["a"],
        approval_status="approved",
    )
    lim = resolve_gate_limits(policy, meta)
    assert lim.min_score == 80.0
    assert lim.max_failed_checks == 3
    assert lim.max_label_chi2 is None


def _report(score, failed, critical=()):
    details = [{"passed": False}] * failed + [{"passed": True}] * 5
    return {"risk_score": score, "critical_failures": list(critical), "details": details}


def test_gate_decision_matches_chapter_3_example():
    from governance.gate_policy import gate_decision

    assert gate_decision(_report(92, 0), "critical") == "PASS"
    assert gate_decision(_report(84, 1), "critical") == "REVIEW_REQUIRED"
    assert gate_decision(_report(81, 4), "medium") == "REVIEW_REQUIRED"
    assert gate_decision(_report(88, 1), None) == "BLOCKED"
    assert gate_decision(_report(95, 1, ["human_oversight"]), "high") == "BLOCKED"


def test_gate_decision_yaml_matches_tier_policy():
    from governance.gate_policy import gate_decision

    path = Path(__file__).resolve().parents[1] / "config" / "governance_gate.yaml"
    policy = load_gate_policy(path)
    for score, failed, tier in [(92, 0, "critical"), (84, 1, "critical"), (81, 4, "medium"),
                                (70, 0, "high"), (59, 0, "low"), (76, 2, "low")]:
        assert gate_decision(_report(score, failed), tier, policy) == \
            gate_decision(_report(score, failed), tier)
