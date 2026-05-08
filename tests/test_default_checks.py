"""Tests for Chapter 3 default risk checks."""

import pytest

from governance.default_checks import (
    ALL_DEFAULT_CHECKS,
    build_default_engine,
    elevated_risk_has_fairness_evidence,
    has_intended_use,
)
from governance.schema import ApprovalStatus, GovernanceMetadata, RiskTier


def test_high_risk_requires_fairness_results():
    meta = GovernanceMetadata(
        model_id="m",
        model_name="m",
        owner="o@x.com",
        business_unit="bu",
        risk_tier=RiskTier.HIGH,
        human_oversight_required=True,
        description="x" * 60,
        training_data_sources=["ds"],
        fairness_results=None,
    )
    assert elevated_risk_has_fairness_evidence(meta) is False
    meta.fairness_results = {"metric": 1.0}
    assert elevated_risk_has_fairness_evidence(meta) is True


def test_intended_use_falls_back_to_description():
    meta = GovernanceMetadata(
        model_id="m",
        model_name="m",
        owner="o@x.com",
        business_unit="bu",
        risk_tier=RiskTier.LOW,
        description="y" * 55,
    )
    assert has_intended_use(meta) is True


def test_default_engine_registers_expected_counts():
    engine = build_default_engine()
    assert len(engine.checks) == len(ALL_DEFAULT_CHECKS)


def test_complete_medium_model_passes_default_library():
    meta = GovernanceMetadata(
        model_id="good",
        model_name="Good Model",
        owner="owner@x.com",
        business_unit="BU",
        risk_tier=RiskTier.MEDIUM,
        approval_status=ApprovalStatus.APPROVED,
        description="Documented purpose narrative that is absolutely longer than fifty characters minimum.",
        training_data_sources=["dataset-a"],
        audit_trail=["reviewed"],
        last_reviewed=None,
    )
    result = build_default_engine().evaluate(meta)
    assert result["passed"] is True
    assert result["risk_score"] == 100.0


def test_rejected_model_fails_gate():
    meta = GovernanceMetadata(
        model_id="bad",
        model_name="Bad Model",
        owner="owner@x.com",
        business_unit="BU",
        risk_tier=RiskTier.MEDIUM,
        approval_status=ApprovalStatus.REJECTED,
        description="x" * 60,
        training_data_sources=["ds"],
        audit_trail=["x"],
    )
    result = build_default_engine().evaluate(meta)
    assert result["passed"] is False
    assert result["critical_failures"]
