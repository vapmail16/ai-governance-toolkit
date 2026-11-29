"""
Tests for Chapter 2 fairness gate workflow.
"""

import pandas as pd

from governance.fairness_gate import evaluate_fairness_gate
from governance.schema import ApprovalStatus, GovernanceMetadata, RiskTier


class DummyModel:
    def predict(self, x_test):  # noqa: ANN001
        return [1 for _ in x_test]


def _metadata() -> GovernanceMetadata:
    return GovernanceMetadata(
        model_id="gate-test-model",
        model_name="Gate Test Model",
        owner="owner@company.com",
        business_unit="Lending",
        risk_tier=RiskTier.CRITICAL,
    )


def test_fairness_gate_passes_when_all_checks_pass(monkeypatch) -> None:
    metadata = _metadata()

    def fake_fairness(*args, **kwargs):  # noqa: ANN002, ANN003
        return {"fairness_violation": False}

    def fake_di(*args, **kwargs):  # noqa: ANN002, ANN003
        return {"di_violation": False}

    monkeypatch.setattr("governance.fairness_gate.run_fairness_analysis", fake_fairness)
    monkeypatch.setattr(
        "governance.fairness_gate.run_disparate_impact_analysis",
        fake_di,
    )

    gate_passed = evaluate_fairness_gate(
        model=DummyModel(),
        X_test=[[0.1], [0.2]],
        y_test=[1, 1],
        sensitive_features=[0, 1],
        df_test=pd.DataFrame({"gender": [0, 1], "loan_approved": [0, 1]}),
        metadata=metadata,
    )

    assert gate_passed is True
    assert metadata.approval_status == ApprovalStatus.PENDING
    assert any("Fairness gate PASSED" in entry for entry in metadata.audit_trail)


def test_fairness_gate_blocks_when_any_check_fails(monkeypatch) -> None:
    metadata = _metadata()

    def fake_fairness(*args, **kwargs):  # noqa: ANN002, ANN003
        return {"fairness_violation": True}

    def fake_di(*args, **kwargs):  # noqa: ANN002, ANN003
        return {"di_violation": False}

    monkeypatch.setattr("governance.fairness_gate.run_fairness_analysis", fake_fairness)
    monkeypatch.setattr(
        "governance.fairness_gate.run_disparate_impact_analysis",
        fake_di,
    )

    gate_passed = evaluate_fairness_gate(
        model=DummyModel(),
        X_test=[[0.1], [0.2]],
        y_test=[1, 1],
        sensitive_features=[0, 1],
        df_test=pd.DataFrame({"gender": [0, 1], "loan_approved": [0, 1]}),
        metadata=metadata,
    )

    assert gate_passed is False
    assert metadata.approval_status == ApprovalStatus.UNDER_REVIEW
    assert any("Fairness gate FAILED" in entry for entry in metadata.audit_trail)


def test_disparate_impact_uses_model_predictions(monkeypatch) -> None:
    metadata = _metadata()
    seen = {}

    def fake_di(df, prediction_col, **kwargs):  # noqa: ANN001, ANN003
        seen["column"] = prediction_col
        seen["values"] = list(df[prediction_col])
        return {"di_violation": False}

    monkeypatch.setattr(
        "governance.fairness_gate.run_fairness_analysis",
        lambda *a, **k: {"fairness_violation": False},
    )
    monkeypatch.setattr("governance.fairness_gate.run_disparate_impact_analysis", fake_di)

    evaluate_fairness_gate(
        model=DummyModel(),
        X_test=[[0.1], [0.2]],
        y_test=[0, 0],
        sensitive_features=[0, 1],
        df_test=pd.DataFrame({"gender": [0, 1], "loan_approved": [0, 0]}),
        metadata=metadata,
    )

    assert seen == {"column": "predicted_approval", "values": [1, 1]}
