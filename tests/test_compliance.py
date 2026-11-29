"""Tests for Chapter 4 regulatory compliance engine."""

from datetime import date, timedelta

from governance.compliance import (
    ComplianceMapper,
    ComplianceMonitor,
    EUAIActRiskTier,
    analyze,
    assemble_documentation,
    classify,
    generate_audit_report,
    infer_controls_and_evidence,
    requirements_for,
    system_context_from_metadata,
)
from governance.compliance.registry import REQUIREMENTS
from governance.schema import ApprovalStatus, GovernanceMetadata, RiskTier


def _sys(**kw):
    base = {"domain": None, "practices": [], "interacts_with_people": False}
    base.update(kw)
    return base


def test_classify_credit_scoring_as_high():
    assert classify(_sys(domain="credit_scoring")) == EUAIActRiskTier.HIGH


def test_classify_prohibited_practice():
    assert (
        classify(_sys(domain="general", practices=["social_scoring"]))
        == EUAIActRiskTier.PROHIBITED
    )


def test_classify_chatbot_as_limited():
    assert classify(_sys(interacts_with_people=True)) == EUAIActRiskTier.LIMITED


def test_classify_minimal_only_when_recorded():
    assert classify(_sys()) == EUAIActRiskTier.MINIMAL


def test_classify_refuses_to_guess():
    import pytest
    with pytest.raises(ValueError, match="Needs review"):
        classify({})
    with pytest.raises(ValueError, match="interacts_with_people"):
        classify({"domain": "marketing", "practices": []})


def test_prohibited_system_scores_zero():
    result = ComplianceMapper().assess(_sys(name="x", practices=["social_scoring"]))
    assert result["compliance_score"] == 0


def test_missing_needs_both_controls_and_evidence_absent():
    req = requirements_for(EUAIActRiskTier.HIGH)[0]
    assert analyze([req], set(), {req.evidence_types[0]})[0].status == "partial"
    assert analyze([req], set(), set())[0].status == "missing"


def test_gap_analysis_partial_vs_missing():
    reqs = requirements_for(EUAIActRiskTier.HIGH)
    art14 = next(r for r in reqs if r.requirement_id == "EU-AIA-ART14")
    findings = analyze(
        [art14],
        {"human_review"},
        {"oversight_procedure"},
    )
    assert findings[0].status == "partial"
    assert "override_mechanism" in findings[0].missing_controls


def test_mapper_credit_scorer_example_score():
    result = ComplianceMapper().assess(
        {
            "name": "retail-credit-scorer-v3",
            "domain": "credit_scoring",
        "practices": [],
        "interacts_with_people": True,
            "practices": [],
            "interacts_with_people": True,
            "implemented_controls": [
                "risk_register",
                "periodic_risk_review",
                "data_lineage",
                "bias_evaluation",
                "accuracy_evaluation",
                "robustness_testing",
            ],
            "available_evidence": [
                "risk_assessment_report",
                "review_log",
                "data_sheet",
                "bias_report",
                "evaluation_report",
                "security_assessment",
            ],
        }
    )
    assert result["tier"] == "high"
    # Six obligations (EU AI Act Articles 9–15 subset + GDPR Art. 22): three satisfied → 50%
    assert result["compliance_score"] == 50
    by_ref = {f.reference: f.status for f in result["findings"]}
    assert by_ref["Article 9"] == "satisfied"
    assert by_ref["Article 11, Annex IV"] == "missing"
    assert by_ref["Article 14"] == "missing"
    assert by_ref["Article 22"] == "missing"


def test_gdpr_art22_applies_to_high_and_limited():
    high_reqs = {r.requirement_id for r in requirements_for(EUAIActRiskTier.HIGH)}
    limited_reqs = {r.requirement_id for r in requirements_for(EUAIActRiskTier.LIMITED)}
    assert "GDPR-ART22" in high_reqs
    assert "GDPR-ART22" in limited_reqs
    assert "GDPR-ART22" not in {r.requirement_id for r in requirements_for(EUAIActRiskTier.MINIMAL)}


def test_assemble_documentation_marks_missing_sections():
    doc = assemble_documentation(
        {"name": "m", "tier": "high"},
        {"general_description": "readme.md"},
    )
    assert doc["compiled_on"]
    present = [s for s in doc["sections"] if s["present"]]
    assert len(present) == 1


def test_generate_audit_report_lists_remediation():
    mapper = ComplianceMapper()
    assessment = mapper.assess(
        {
            "name": "retail-credit-scorer-v3",
            "domain": "credit_scoring",
        "practices": [],
        "interacts_with_people": True,
            "practices": [],
            "interacts_with_people": True,
            "implemented_controls": [
                "risk_register",
                "periodic_risk_review",
                "data_lineage",
                "bias_evaluation",
                "accuracy_evaluation",
                "robustness_testing",
            ],
            "available_evidence": [
                "risk_assessment_report",
                "review_log",
                "data_sheet",
                "bias_report",
                "evaluation_report",
                "security_assessment",
            ],
        }
    )
    doc = assemble_documentation(assessment, {})
    report = generate_audit_report(assessment, doc)
    assert "retail-credit-scorer-v3" in report
    assert "Remediation actions" in report
    assert "Article 14" in report


def test_infer_controls_from_governance_metadata():
    meta = GovernanceMetadata(
        model_id="x",
        model_name="x",
        owner="o@c.com",
        business_unit="Lending",
        risk_tier=RiskTier.CRITICAL,
        description="Credit model " * 10,
        training_data_sources=["lake.v1"],
        fairness_results={"dp": 0.9},
        held_out_accuracy=0.91,
        human_oversight_required=True,
        audit_trail=["reviewed"],
    )
    controls, evidence = infer_controls_and_evidence(meta)
    assert "data_lineage" in controls
    assert "bias_evaluation" in controls
    assert "bias_report" in evidence


def test_system_context_from_metadata_uses_domain():
    meta = GovernanceMetadata(
        model_id="c",
        model_name="Credit",
        owner="o@c.com",
        business_unit="Lending",
        risk_tier=RiskTier.HIGH,
        regulatory_domain="credit_scoring",
        description="x" * 60,
        training_data_sources=["t"],
        audit_trail=["e"],
        approval_status=ApprovalStatus.APPROVED,
    )
    ctx = system_context_from_metadata(meta)
    assert ctx["domain"] == "credit_scoring"
    assert "data_lineage" in ctx["implemented_controls"]


def test_compliance_monitor_flags_stale_evidence():
    mapper = ComplianceMapper()
    system = {
        "name": "m",
        "domain": "credit_scoring",
        "practices": [],
        "interacts_with_people": True,
        "implemented_controls": [
            "risk_register",
            "periodic_risk_review",
            "data_lineage",
            "bias_evaluation",
            "accuracy_evaluation",
            "robustness_testing",
            "technical_documentation",
            "human_review",
            "override_mechanism",
        ],
        "available_evidence": [
            "risk_assessment_report",
            "review_log",
            "data_sheet",
            "bias_report",
            "evaluation_report",
            "security_assessment",
            "model_card",
            "annex_iv_dossier",
            "oversight_procedure",
            "override_log",
        ],
    }
    old = date.today() - timedelta(days=200)
    evidence_dates = {k: old for k in system["available_evidence"]}
    out = ComplianceMonitor(mapper, evidence_max_age_days=180).check(system, evidence_dates)
    assert out["healthy"] is False
    assert any("older than" in a for a in out["alerts"])
