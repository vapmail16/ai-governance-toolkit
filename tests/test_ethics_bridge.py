"""Tests for HITL → compliance metadata bridge."""

from governance.compliance import ComplianceMapper, system_context_from_metadata
from governance.ethics.review import record_review
from governance.schema import GovernanceMetadata, RiskTier
from governance.workflow.compliance_bridge import apply_hitl_to_metadata, controls_from_reviews


def test_controls_from_reviews_override():
    records = [
        record_review("a", 40, "review", "r@co.com", "override", "exception"),
    ]
    assert controls_from_reviews(records) == {"human_review", "override_mechanism"}


def test_apply_hitl_improves_compliance_score():
    meta = GovernanceMetadata(
        model_id="hitl-demo",
        model_name="HITL Demo",
        owner="owner@co.com",
        business_unit="Lending",
        risk_tier=RiskTier.HIGH,
        regulatory_domain="credit_scoring",
        description="Credit decision model " * 8,
        human_oversight_required=False,
    )
    mapper = ComplianceMapper()

    def art14_status(assessment: dict) -> str:
        for finding in assessment["findings"]:
            if finding.requirement_id == "EU-AIA-ART14":
                return finding.status
        return "missing"

    before_status = art14_status(mapper.assess(system_context_from_metadata(meta)))
    records = [record_review("x", 50, "review", "rev@co.com", "approve", "checked")]
    updated = apply_hitl_to_metadata(meta, records)
    after_status = art14_status(mapper.assess(system_context_from_metadata(updated)))
    assert updated.human_oversight_required is True
    assert "human_review" in updated.implemented_controls
    assert "oversight_procedure" in updated.available_evidence
    assert before_status == "missing"
    assert after_status == "partial"
