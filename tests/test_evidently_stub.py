"""Tests for offline Evidently-style metric imports (no Evidently SDK)."""

from governance.monitoring.evidently_stub import merge_evidently_metrics_into_metadata
from governance.schema import GovernanceMetadata, RiskTier


def _minimal_meta():
    return GovernanceMetadata(
        model_id="m",
        model_name="m",
        owner="o@c.com",
        business_unit="BU",
        risk_tier=RiskTier.MEDIUM,
        description="x" * 55,
        training_data_sources=["ds"],
        audit_trail=["r"],
    )


def test_flat_payload_updates_psi_fields():
    payload = {"input_psi": 0.11, "output_psi": 0.22}
    meta = merge_evidently_metrics_into_metadata(_minimal_meta(), payload)
    assert meta.current_input_psi == 0.11
    assert meta.current_output_psi == 0.22


def test_nested_metrics_payload():
    payload = {"metrics": {"dataset_drift": {"psi": 0.19}, "prediction_drift": {"psi": 0.07}}}
    meta = merge_evidently_metrics_into_metadata(_minimal_meta(), payload)
    assert meta.current_input_psi == 0.19
    assert meta.current_output_psi == 0.07


def test_partial_payload_leaves_none():
    meta = merge_evidently_metrics_into_metadata(_minimal_meta(), {})
    assert meta.current_input_psi is None
    assert meta.current_output_psi is None
