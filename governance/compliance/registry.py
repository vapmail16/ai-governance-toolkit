"""Requirement registry for compliance mapping (Chapter 4)."""

from __future__ import annotations

from governance.compliance.requirements import EUAIActRiskTier, RegulatoryRequirement

HIGH = (EUAIActRiskTier.HIGH,)
HIGH_AND_LIMITED = (EUAIActRiskTier.HIGH, EUAIActRiskTier.LIMITED)

REQUIREMENTS: list[RegulatoryRequirement] = [
    RegulatoryRequirement(
        "EU-AIA-ART9",
        "EU AI Act",
        "Article 9",
        "Risk management system across the lifecycle",
        HIGH,
        ("risk_register", "periodic_risk_review"),
        ("risk_assessment_report", "review_log"),
    ),
    RegulatoryRequirement(
        "EU-AIA-ART10",
        "EU AI Act",
        "Article 10",
        "Data governance and representativeness",
        HIGH,
        ("data_lineage", "bias_evaluation"),
        ("data_sheet", "bias_report"),
    ),
    RegulatoryRequirement(
        "EU-AIA-ART11",
        "EU AI Act",
        "Article 11, Annex IV",
        "Technical documentation",
        HIGH,
        ("technical_documentation",),
        ("model_card", "annex_iv_dossier"),
    ),
    RegulatoryRequirement(
        "EU-AIA-ART14",
        "EU AI Act",
        "Article 14",
        "Human oversight",
        HIGH,
        ("human_review", "override_mechanism"),
        ("oversight_procedure", "override_log"),
    ),
    RegulatoryRequirement(
        "EU-AIA-ART15",
        "EU AI Act",
        "Article 15",
        "Accuracy, robustness, and cybersecurity",
        HIGH,
        ("accuracy_evaluation", "robustness_testing"),
        ("evaluation_report", "security_assessment"),
    ),
    RegulatoryRequirement(
        "GDPR-ART22",
        "GDPR",
        "Article 22",
        "Automated decision-making safeguards",
        HIGH_AND_LIMITED,
        ("automated_decision_safeguards", "human_review"),
        ("adp_impact_assessment", "opt_out_procedure"),
    ),
]


def requirements_for(tier: EUAIActRiskTier) -> list[RegulatoryRequirement]:
    """Return every requirement that binds a system in the given EU AI Act tier."""
    return [r for r in REQUIREMENTS if tier in r.applies_to]
