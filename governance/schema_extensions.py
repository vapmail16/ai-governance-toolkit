"""
Schema Extensions Example

This module demonstrates how to extend the base GovernanceMetadata schema
to capture industry-specific or organization-specific governance requirements.

The example shows a financial services extension that adds fields for
model validation, regulatory classification, and materiality thresholds.
"""

from datetime import datetime
from typing import Optional
from pydantic import Field
from .schema import GovernanceMetadata, utc_now


class FinancialServicesMetadata(GovernanceMetadata):
    """
    Extended governance metadata for financial services organizations.

    Adds fields specific to banking and financial services regulatory requirements,
    including SR 11-7 model risk management guidance and independent validation.

    All existing governance tools continue to work with this extended schema.
    """

    model_validation_date: Optional[datetime] = Field(
        default=None,
        description="Date of most recent independent model validation"
    )

    independent_validator: Optional[str] = Field(
        default=None,
        description="Name of independent validator (must be separate from model development)"
    )

    sr_11_7_classification: Optional[str] = Field(
        default=None,
        description="SR 11-7 model tier classification (Tier 1, Tier 2, or Tier 3)"
    )

    materiality_threshold: Optional[float] = Field(
        default=None,
        description="Materiality threshold for model decisions (in dollars or percentage)",
        ge=0.0
    )

    regulatory_reporting_required: bool = Field(
        default=False,
        description="Whether this model requires regulatory reporting (e.g., CCAR, DFAST)"
    )

    backtesting_frequency_days: Optional[int] = Field(
        default=None,
        description="Required frequency for backtesting (in days)",
        ge=1
    )

    def validate_model(self, validator: str) -> None:
        """
        Record a model validation event.

        Args:
            validator: Name of the independent validator
        """
        self.model_validation_date = utc_now()
        self.independent_validator = validator
        self.mark_reviewed()
        self.add_audit_entry(f"Model validated by {validator}")


class HealthcareMetadata(GovernanceMetadata):
    """
    Extended governance metadata for healthcare organizations.

    Adds fields for clinical validation, patient population tracking,
    and regulatory compliance specific to healthcare AI systems.
    """

    clinical_review_date: Optional[datetime] = Field(
        default=None,
        description="Date of clinical review by medical professional"
    )

    clinical_reviewer: Optional[str] = Field(
        default=None,
        description="Name and credentials of clinical reviewer"
    )

    patient_populations: list[str] = Field(
        default_factory=list,
        description="Patient populations this model has been validated for"
    )

    clinical_decision_support: bool = Field(
        default=False,
        description="Whether this qualifies as a clinical decision support system"
    )

    fda_classification: Optional[str] = Field(
        default=None,
        description="FDA device classification if applicable (e.g., Class I, II, or III)"
    )

    hipaa_compliance_verified: bool = Field(
        default=False,
        description="Whether HIPAA compliance has been verified"
    )

    def record_clinical_review(self, reviewer: str, populations: list[str]) -> None:
        """
        Record a clinical review event.

        Args:
            reviewer: Name and credentials of clinical reviewer
            populations: Patient populations reviewed
        """
        self.clinical_review_date = utc_now()
        self.clinical_reviewer = reviewer
        self.patient_populations.extend(populations)
        self.mark_reviewed()
        self.add_audit_entry(
            f"Clinical review completed by {reviewer} for populations: {', '.join(populations)}"
        )


# Example usage demonstrating compatibility with base schema
if __name__ == "__main__":
    # Create a financial services model record
    fs_model = FinancialServicesMetadata(
        model_id="credit-scoring-v2.1",
        model_name="Consumer Credit Scoring Model",
        owner="jane.smith@bank.com",
        business_unit="Consumer Lending",
        risk_tier="critical",
        description="ML model for consumer credit decisioning",
        compliance_tags=["SR_11_7_TIER_1", "FAIR_LENDING", "ECOA"],
        sr_11_7_classification="Tier 1",
        materiality_threshold=1000000.0,
        regulatory_reporting_required=True,
        backtesting_frequency_days=90
    )

    # Use the extended methods
    fs_model.validate_model("Independent Validation Team")

    print("Financial Services Model:")
    print(f"  Model ID: {fs_model.model_id}")
    print(f"  SR 11-7 Classification: {fs_model.sr_11_7_classification}")
    print(f"  Last Validated: {fs_model.model_validation_date}")
    print(f"  Audit Trail Entries: {len(fs_model.audit_trail)}")

    # Create a healthcare model record
    hc_model = HealthcareMetadata(
        model_id="diagnostic-assist-v1.0",
        model_name="Radiology Diagnostic Assistant",
        owner="dr.john.doe@hospital.org",
        business_unit="Radiology",
        risk_tier="high",
        description="AI assistant for identifying abnormalities in chest X-rays",
        compliance_tags=["HIPAA", "FDA_CLASS_II", "CLINICAL_DECISION_SUPPORT"],
        clinical_decision_support=True,
        fda_classification="Class II",
        hipaa_compliance_verified=True
    )

    # Use the extended methods
    hc_model.record_clinical_review(
        "Dr. Sarah Johnson, MD, Board Certified Radiologist",
        ["Adult patients", "Pediatric patients over 12"]
    )

    print("\nHealthcare Model:")
    print(f"  Model ID: {hc_model.model_id}")
    print(f"  FDA Classification: {hc_model.fda_classification}")
    print(f"  Clinical Reviewer: {hc_model.clinical_reviewer}")
    print(f"  Patient Populations: {', '.join(hc_model.patient_populations)}")
    print(f"  Audit Trail Entries: {len(hc_model.audit_trail)}")

    # Demonstrate that all base schema methods work
    print("\n--- Base Schema Compatibility ---")
    hc_model.submit_for_review(hc_model.owner)
    hc_model.approve("Governance Committee")
    print(f"Approval Status: {hc_model.approval_status}")
    print(f"Latest audit entry: {hc_model.audit_trail[-1]}")
