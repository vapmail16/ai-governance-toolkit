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

    class Config:
        """Pydantic configuration"""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        use_enum_values = True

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
