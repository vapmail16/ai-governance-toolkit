"""
Governance Metadata Schema

This module defines the core governance metadata schema using Pydantic.
Every AI model in your organization should have a governance record that
captures identity, ownership, risk classification, approval status, and audit history.

The schema enforces data validation and provides a structured, machine-readable
format for tracking AI models throughout their lifecycle.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RiskTier(str, Enum):
    """
    Risk classification levels for AI models.

    - LOW: Minimal risk models with limited impact
    - MEDIUM: Models with moderate business or user impact
    - HIGH: Models making decisions that significantly affect people or business
    - CRITICAL: Models in regulated domains or with potential for severe harm
    """
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ApprovalStatus(str, Enum):
    """
    Approval workflow states for AI models.

    - PENDING: Awaiting initial review
    - UNDER_REVIEW: Currently being evaluated by governance team
    - APPROVED: Approved for deployment/production use
    - REJECTED: Not approved; must not be deployed
    """
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class GovernanceMetadata(BaseModel):
    """
    Core governance metadata schema for AI models.

    This schema captures all essential governance information for an AI model,
    including identity, ownership, risk assessment, approval status, and audit trail.

    Attributes:
        model_id: Unique identifier for the model (e.g., UUID or naming convention)
        model_name: Human-readable name for the model
        owner: Individual accountable for the model (must be a person, not a team)
        business_unit: Organization unit responsible for the model
        risk_tier: Risk classification (low, medium, high, critical)
        approval_status: Current approval state in governance workflow
        created_at: Timestamp when the model was first registered
        last_reviewed: Timestamp of most recent governance review
        audit_trail: Chronological list of governance events and decisions
        compliance_tags: Regulatory frameworks and policies that apply
        description: Brief description of model purpose and use case
    """

    model_id: str = Field(
        ...,
        description="Unique identifier for the model across the organization",
        min_length=1
    )

    model_name: str = Field(
        ...,
        description="Human-readable name for the model",
        min_length=1
    )

    owner: str = Field(
        ...,
        description="Individual accountable for this model (name or email)",
        min_length=1
    )

    business_unit: str = Field(
        ...,
        description="Business unit or department responsible for the model",
        min_length=1
    )

    risk_tier: RiskTier = Field(
        ...,
        description="Risk classification level"
    )

    approval_status: ApprovalStatus = Field(
        default=ApprovalStatus.PENDING,
        description="Current approval status in governance workflow"
    )

    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when model was first registered"
    )

    last_reviewed: Optional[datetime] = Field(
        default=None,
        description="Timestamp of most recent governance review"
    )

    audit_trail: List[str] = Field(
        default_factory=list,
        description="Chronological list of governance events and decisions"
    )

    compliance_tags: List[str] = Field(
        default_factory=list,
        description="Regulatory frameworks and policies that apply (e.g., EU_AI_ACT_HIGH, GDPR)"
    )

    description: str = Field(
        default="",
        description="Brief description of model purpose and use case"
    )

    fairness_results: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Structured fairness evaluation outputs from Chapter 2 checks"
    )

    explanation_references: List[str] = Field(
        default_factory=list,
        description="References to persisted explanation artifacts"
    )

    business_owner: Optional[str] = Field(
        default=None,
        description="Business accountable owner; risk checks fall back to owner if unset",
    )
    technical_owner: Optional[str] = Field(
        default=None,
        description="Technical owner; risk checks fall back to owner if unset",
    )
    intended_use: Optional[str] = Field(
        default=None,
        description="Documented intended use narrative; falls back to description in checks",
    )
    training_data_sources: List[str] = Field(
        default_factory=list,
        description="Documented training data sources or dataset identifiers",
    )
    human_oversight_required: bool = Field(
        default=False,
        description="Whether human oversight is declared for high-impact models",
    )
    monitoring_plan_documented: bool = Field(
        default=False,
        description="Whether continuous monitoring is documented for this model",
    )
    current_input_psi: Optional[float] = Field(
        default=None,
        description="Latest population stability index (PSI) for input features",
    )
    current_output_psi: Optional[float] = Field(
        default=None,
        description="Latest PSI or drift metric on model outputs / predictions",
    )
    output_label_drift_chi2: Optional[float] = Field(
        default=None,
        description="Pearson chi-square statistic for baseline vs current label counts (Chapter 3)",
    )
    held_out_accuracy: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Reported accuracy on held-out test set when available (0–1)",
    )

    regulatory_domain: Optional[str] = Field(
        default=None,
        description="EU AI Act Annex III domain key (e.g. credit_scoring, employment)",
    )
    regulatory_practices: List[str] = Field(
        default_factory=list,
        description="Practices for EU AI Act classifier (e.g. social_scoring if applicable)",
    )
    interacts_with_people: bool = Field(
        default=False,
        description="Whether the system interacts directly with people (limited-risk transparency)",
    )
    implemented_controls: List[str] = Field(
        default_factory=list,
        description="Control identifiers implemented for regulatory crosswalk (Chapter 4)",
    )
    available_evidence: List[str] = Field(
        default_factory=list,
        description="Evidence artifact identifiers available for regulatory crosswalk (Chapter 4)",
    )
    annex_iv_artifacts: List[str] = Field(
        default_factory=list,
        description="Annex IV documentation section keys with present artifacts",
    )

    class Config:
        """Pydantic configuration"""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        use_enum_values = True

    def effective_intended_use(self) -> str:
        """Narrative used for documentation completeness checks (Chapter 3)."""
        return (self.intended_use or self.description or "").strip()

    def effective_business_owner(self) -> str:
        return (self.business_owner or self.owner or "").strip()

    def effective_technical_owner(self) -> str:
        return (self.technical_owner or self.owner or "").strip()

    def add_audit_entry(self, entry: str) -> None:
        """
        Add an entry to the audit trail with timestamp.

        Args:
            entry: Description of the governance event
        """
        timestamp = datetime.now().isoformat()
        self.audit_trail.append(f"[{timestamp}] {entry}")

    def mark_reviewed(self) -> None:
        """Update last_reviewed timestamp and add audit entry."""
        self.last_reviewed = datetime.now()
        self.add_audit_entry("Governance review completed")

    def approve(self, approver: str) -> None:
        """
        Approve the model for deployment.

        Args:
            approver: Name or identifier of the person approving
        """
        self.approval_status = ApprovalStatus.APPROVED
        self.mark_reviewed()
        self.add_audit_entry(f"Approved by {approver}")

    def reject(self, reviewer: str, reason: str) -> None:
        """
        Reject the model deployment.

        Args:
            reviewer: Name or identifier of the person rejecting
            reason: Explanation for rejection
        """
        self.approval_status = ApprovalStatus.REJECTED
        self.mark_reviewed()
        self.add_audit_entry(f"Rejected by {reviewer}: {reason}")
