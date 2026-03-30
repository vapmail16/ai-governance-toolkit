"""
Tests for Chapter 2 explainability helpers.
"""

from governance.explainability import explain_prediction, generate_adverse_action_notice
from governance.schema import GovernanceMetadata, RiskTier


class DummyLinearModel:
    """Simple model stub exposing linear coefficients."""

    coef_ = [[-0.2, -0.5, 0.3, -0.1]]


def _metadata() -> GovernanceMetadata:
    return GovernanceMetadata(
        model_id="explain-test-model",
        model_name="Explainability Test Model",
        owner="owner@company.com",
        business_unit="Lending",
        risk_tier=RiskTier.HIGH,
    )


def test_explain_prediction_returns_expected_structure(tmp_path) -> None:  # noqa: ANN001
    metadata = _metadata()
    model = DummyLinearModel()
    feature_names = ["income", "debt_ratio", "savings", "recent_inquiries"]
    X_instance = [[50.0, 2.0, 1.5, 3.0]]

    explanation = explain_prediction(
        model=model,
        X_instance=X_instance,
        feature_names=feature_names,
        metadata=metadata,
        output_dir=tmp_path,
    )

    assert "base_value" in explanation
    assert "features" in explanation
    assert "explanation_reference" in explanation
    assert explanation["backend"] in {"shap", "fallback"}
    assert set(explanation["features"].keys()) == set(feature_names)
    assert explanation["explanation_reference"].endswith(".json")
    assert any("SHAP: top_feature=" in entry for entry in metadata.audit_trail)


def test_generate_adverse_action_notice_top_three_negative_features() -> None:
    explanation = {
        "base_value": 0.0,
        "features": {
            "income": {"value": 50.0, "shap_value": -0.1},
            "debt_ratio": {"value": 2.0, "shap_value": -0.9},
            "savings": {"value": 1.5, "shap_value": 0.2},
            "recent_inquiries": {"value": 3.0, "shap_value": -0.4},
            "credit_history": {"value": 1.0, "shap_value": -0.7},
        },
    }

    notice = generate_adverse_action_notice(explanation)

    assert notice["primary_reasons"] == [
        "debt_ratio",
        "credit_history",
        "recent_inquiries",
    ]
    assert "explanation_reference" in notice
