"""Chapter 3 schema helpers."""

from governance.schema import GovernanceMetadata, RiskTier


def test_effective_fields_fallback_to_owner_and_description():
    meta = GovernanceMetadata(
        model_id="x",
        model_name="n",
        owner="owner@co.com",
        business_unit="BU",
        risk_tier=RiskTier.MEDIUM,
        description="Fallback narrative used when intended_use absent " + "x" * 40,
    )
    assert meta.effective_business_owner() == "owner@co.com"
    assert meta.effective_technical_owner() == "owner@co.com"
    assert len(meta.effective_intended_use()) >= 50


def test_explicit_intended_use_overrides_description():
    meta = GovernanceMetadata(
        model_id="x",
        model_name="n",
        owner="o@c.com",
        business_unit="BU",
        risk_tier=RiskTier.MEDIUM,
        description="short",
        intended_use="Explicit intended use text that is longer than fifty characters required.",
    )
    assert "Explicit intended use" in meta.effective_intended_use()


def test_held_out_accuracy_optional_validation():
    meta = GovernanceMetadata(
        model_id="x",
        model_name="n",
        owner="o@c.com",
        business_unit="BU",
        risk_tier=RiskTier.CRITICAL,
        held_out_accuracy=0.91,
        human_oversight_required=True,
        fairness_results={"ok": True},
        monitoring_plan_documented=True,
        description="x" * 60,
        training_data_sources=["t"],
        audit_trail=["r"],
    )
    assert meta.held_out_accuracy == 0.91
