"""
Tests for governance metadata schema
"""

import pytest
from datetime import datetime
from governance.schema import GovernanceMetadata, RiskTier, ApprovalStatus


def test_create_basic_metadata():
    """Test creating a basic governance metadata record."""
    metadata = GovernanceMetadata(
        model_id="test-model-001",
        model_name="Test Model",
        owner="test.owner@company.com",
        business_unit="Test Unit",
        risk_tier=RiskTier.MEDIUM,
        description="A test model"
    )

    assert metadata.model_id == "test-model-001"
    assert metadata.approval_status == ApprovalStatus.PENDING
    assert isinstance(metadata.created_at, datetime)
    assert len(metadata.audit_trail) == 0


def test_add_audit_entry():
    """Test adding audit trail entries."""
    metadata = GovernanceMetadata(
        model_id="test-model-002",
        model_name="Test Model 2",
        owner="test.owner@company.com",
        business_unit="Test Unit",
        risk_tier=RiskTier.LOW
    )

    metadata.add_audit_entry("Test event")
    assert len(metadata.audit_trail) == 1
    assert "Test event" in metadata.audit_trail[0]


def test_approve_model():
    """Test model approval workflow."""
    metadata = GovernanceMetadata(
        model_id="test-model-003",
        model_name="Test Model 3",
        owner="test.owner@company.com",
        business_unit="Test Unit",
        risk_tier=RiskTier.HIGH
    )

    metadata.submit_for_review(metadata.owner)
    metadata.approve("John Doe")

    assert metadata.approval_status == ApprovalStatus.APPROVED
    assert metadata.last_reviewed is not None
    assert any("Approved by John Doe" in entry for entry in metadata.audit_trail)


def test_reject_model():
    """Test model rejection workflow."""
    metadata = GovernanceMetadata(
        model_id="test-model-004",
        model_name="Test Model 4",
        owner="test.owner@company.com",
        business_unit="Test Unit",
        risk_tier=RiskTier.CRITICAL
    )

    metadata.submit_for_review(metadata.owner)
    metadata.reject("Jane Smith", "Insufficient documentation")

    assert metadata.approval_status == ApprovalStatus.REJECTED
    assert metadata.last_reviewed is not None
    assert any("Rejected by Jane Smith" in entry for entry in metadata.audit_trail)
    assert any("Insufficient documentation" in entry for entry in metadata.audit_trail)


def test_compliance_tags():
    """Test compliance tags functionality."""
    metadata = GovernanceMetadata(
        model_id="test-model-005",
        model_name="Test Model 5",
        owner="test.owner@company.com",
        business_unit="Test Unit",
        risk_tier=RiskTier.HIGH,
        compliance_tags=["EU_AI_ACT_HIGH", "GDPR", "SR_11_7"]
    )

    assert "EU_AI_ACT_HIGH" in metadata.compliance_tags
    assert "GDPR" in metadata.compliance_tags
    assert len(metadata.compliance_tags) == 3


def test_risk_tier_enum():
    """Test risk tier enumeration values."""
    assert RiskTier.LOW == "low"
    assert RiskTier.MEDIUM == "medium"
    assert RiskTier.HIGH == "high"
    assert RiskTier.CRITICAL == "critical"


def test_approval_status_enum():
    """Test approval status enumeration values."""
    assert ApprovalStatus.PENDING == "pending"
    assert ApprovalStatus.UNDER_REVIEW == "under_review"
    assert ApprovalStatus.APPROVED == "approved"
    assert ApprovalStatus.REJECTED == "rejected"


def _model(owner="priya.shah"):
    return GovernanceMetadata(model_id="credit-001", model_name="Credit Scorer",
                              owner=owner, business_unit="Retail Lending",
                              risk_tier=RiskTier.HIGH)


def test_approval_requires_review_first():
    import pytest
    with pytest.raises(ValueError, match="Cannot move from pending to approved"):
        _model().approve("j.doe")


def test_owner_cannot_self_approve():
    import pytest
    m = _model(); m.submit_for_review(m.owner)
    with pytest.raises(ValueError, match="owner cannot approve"):
        m.approve("Priya.Shah")


def test_anonymous_approval_and_empty_reason_rejected():
    import pytest
    m = _model(); m.submit_for_review(m.owner)
    with pytest.raises(ValueError, match="accountable person"):
        m.approve("")
    with pytest.raises(ValueError, match="reason is required"):
        m.reject("j.doe", " ")


def test_rejected_model_returns_to_pending():
    m = _model(); m.submit_for_review(m.owner); m.reject("j.doe", "missing docs")
    m.resubmit(m.owner)
    assert m.approval_status == ApprovalStatus.PENDING


def test_timestamps_are_utc():
    m = _model(); m.add_audit_entry("x")
    assert m.created_at.tzinfo is not None
    assert m.audit_trail[-1].startswith("[") and "+00:00]" in m.audit_trail[-1]
