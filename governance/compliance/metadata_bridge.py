"""Bridge GovernanceMetadata to compliance engine inputs (Chapter 4)."""

from __future__ import annotations

from typing import Any, Dict, List, Set, Tuple

from governance.schema import GovernanceMetadata


def infer_controls_and_evidence(meta: GovernanceMetadata) -> Tuple[Set[str], Set[str]]:
    """
    Map Chapter 1–3 governance fields onto compliance control and evidence identifiers.
    """
    controls: Set[str] = set(meta.implemented_controls or [])
    evidence: Set[str] = set(meta.available_evidence or [])

    if meta.audit_trail or meta.last_reviewed:
        controls.add("risk_register")
        evidence.add("review_log")
        evidence.add("risk_assessment_report")

    if meta.training_data_sources:
        controls.add("data_lineage")

    if meta.fairness_results is not None:
        controls.add("bias_evaluation")
        evidence.add("bias_report")
        evidence.add("data_sheet")

    if meta.held_out_accuracy is not None:
        controls.add("accuracy_evaluation")
        evidence.add("evaluation_report")

    if meta.human_oversight_required:
        controls.add("human_review")

    if meta.explanation_references:
        controls.add("technical_documentation")
        evidence.add("model_card")

    if meta.monitoring_plan_documented:
        controls.add("periodic_risk_review")
        controls.add("robustness_testing")
        evidence.add("security_assessment")

    for key in meta.annex_iv_artifacts or []:
        evidence.add(key)
        if key in {
            "general_description",
            "development_process",
            "data_governance",
            "performance_metrics",
            "risk_management",
            "human_oversight",
            "changes_log",
        }:
            controls.add("technical_documentation")

    return controls, evidence


def build_annex_artifacts(meta: GovernanceMetadata) -> Dict[str, str]:
    """Map governance metadata to Annex IV section artifact keys."""
    artifacts: Dict[str, str] = {}
    if meta.description or meta.intended_use:
        artifacts["general_description"] = f"governance://{meta.model_id}/description"
    if meta.training_data_sources:
        artifacts["data_governance"] = f"governance://{meta.model_id}/training_data"
    if meta.held_out_accuracy is not None or meta.fairness_results:
        artifacts["performance_metrics"] = f"governance://{meta.model_id}/evaluations"
    if meta.audit_trail:
        artifacts["risk_management"] = f"governance://{meta.model_id}/audit_trail"
    if meta.human_oversight_required:
        artifacts["human_oversight"] = f"governance://{meta.model_id}/oversight"
    if meta.last_reviewed:
        artifacts["changes_log"] = f"governance://{meta.model_id}/last_reviewed"
    for key in meta.annex_iv_artifacts or []:
        artifacts[key] = f"governance://{meta.model_id}/{key}"
    return artifacts


def system_context_from_metadata(meta: GovernanceMetadata) -> Dict[str, Any]:
    """Build the system dict consumed by ComplianceMapper."""
    controls, evidence = infer_controls_and_evidence(meta)
    return {
        "name": meta.model_id,
        "domain": meta.regulatory_domain,
        "practices": list(meta.regulatory_practices or []),
        "interacts_with_people": meta.interacts_with_people,
        "compliance_tags": list(meta.compliance_tags or []),
        "implemented_controls": sorted(controls),
        "available_evidence": sorted(evidence),
    }


def evidence_dates_from_metadata(
    meta: GovernanceMetadata,
    evidence_ids: List[str],
) -> Dict[str, Any]:
    """
    Build evidence freshness map for ComplianceMonitor.

    Uses last_reviewed for all items when present; otherwise omits (not stale-checked).
    """
    if meta.last_reviewed is None:
        return {}
    day = meta.last_reviewed.date() if hasattr(meta.last_reviewed, "date") else meta.last_reviewed
    return {eid: day for eid in evidence_ids}
