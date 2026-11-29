"""
Tests for Chapter 2 fairness analysis utilities.
"""

from governance.schema import GovernanceMetadata, RiskTier
from governance.fairness import run_disparate_impact_analysis, run_fairness_analysis


def _metadata() -> GovernanceMetadata:
    return GovernanceMetadata(
        model_id="fairness-test-model",
        model_name="Fairness Test Model",
        owner="owner@company.com",
        business_unit="Risk",
        risk_tier=RiskTier.HIGH,
    )


def test_run_fairness_analysis_returns_expected_shape() -> None:
    metadata = _metadata()

    y_true = [1, 1, 1, 1, 0, 0, 0, 0]
    y_pred = [1, 1, 1, 0, 0, 0, 0, 0]
    sensitive_features = [0, 0, 1, 1, 0, 0, 1, 1]

    result = run_fairness_analysis(y_true, y_pred, sensitive_features, metadata)

    assert "demographic_parity_difference" in result
    assert "equalized_odds_difference" in result
    assert "by_group_accuracy" in result
    assert "overall_accuracy" in result
    assert "fairness_violation" in result
    assert "metric_thresholds" in result
    assert "calculation_backend" in result
    assert isinstance(result["by_group_accuracy"], dict)
    assert isinstance(result["fairness_violation"], bool)
    assert result["metric_thresholds"] == {"dpd": 0.1, "eod": 0.1}
    assert any("Fairness:" in entry for entry in metadata.audit_trail)


def test_run_fairness_analysis_threshold_boundary_not_violation() -> None:
    metadata = _metadata()

    # Group 0 approval rate = 0.6 (6/10), group 1 = 0.5 (5/10), DPD = 0.1.
    y_true = [1] * 20
    y_pred = [1] * 6 + [0] * 4 + [1] * 5 + [0] * 5
    sensitive_features = [0] * 10 + [1] * 10

    result = run_fairness_analysis(y_true, y_pred, sensitive_features, metadata)

    assert result["demographic_parity_difference"] == 0.1
    assert result["fairness_violation"] is False


def test_run_disparate_impact_analysis_threshold_boundary_not_violation() -> None:
    import pandas as pd

    metadata = _metadata()

    # Privileged group (gender=1): favorable rate = 5/10 = 0.5
    # Unprivileged group (gender=0): favorable rate = 4/10 = 0.4
    # DI = 0.4 / 0.5 = 0.8 (boundary, should pass)
    df = pd.DataFrame(
        {
            "loan_approved": [1] * 5 + [0] * 5 + [1] * 4 + [0] * 6,
            "gender": [1] * 10 + [0] * 10,
        }
    )

    result = run_disparate_impact_analysis(
        df=df,
        prediction_col="loan_approved",
        protected_col="gender",
        privileged_val=1,
        metadata=metadata,
    )

    assert result["disparate_impact"] == 0.8
    assert result["di_violation"] is False
    assert result["di_threshold"] == 0.8
    assert "calculation_backend" in result
    assert any("Disparate impact:" in entry for entry in metadata.audit_trail)
