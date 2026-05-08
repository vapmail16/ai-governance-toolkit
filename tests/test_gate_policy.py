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
    assert lim.min_score == 88.0
    assert lim.max_failed_checks == 1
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
    assert lim.min_score == 78.0
    assert lim.max_failed_checks == 4
    assert lim.max_label_chi2 is None
