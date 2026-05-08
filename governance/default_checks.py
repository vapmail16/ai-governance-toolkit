"""
Default risk checks library (Chapter 3).

Five categories: documentation, risk tier, validation, approval, monitoring.
"""

from __future__ import annotations

from typing import Any, Callable, List

from governance.risk_engine import RiskCheck, RiskScoringEngine

# PSI thresholds align with chapter narrative (domain-tunable per model).
INPUT_PSI_ALERT_THRESHOLD = 0.25
OUTPUT_PSI_ALERT_THRESHOLD = 0.25


def _tier_lower(meta: Any) -> str:
    t = getattr(meta, "risk_tier", None)
    if t is None:
        return ""
    if hasattr(t, "value"):
        return str(t.value).lower()
    return str(t).lower()


def _approval_lower(meta: Any) -> str:
    s = getattr(meta, "approval_status", None)
    if s is None:
        return ""
    if hasattr(s, "value"):
        return str(s.value).lower()
    return str(s).lower()


def _intended_use_text(meta: Any) -> str:
    fn = getattr(meta, "effective_intended_use", None)
    if callable(fn):
        return fn()
    intended = getattr(meta, "intended_use", None)
    desc = getattr(meta, "description", "") or ""
    return (intended or desc or "").strip()


def _business_owner_text(meta: Any) -> str:
    fn = getattr(meta, "effective_business_owner", None)
    if callable(fn):
        return fn()
    return (getattr(meta, "business_owner", None) or getattr(meta, "owner", "") or "").strip()


def _technical_owner_text(meta: Any) -> str:
    fn = getattr(meta, "effective_technical_owner", None)
    if callable(fn):
        return fn()
    return (getattr(meta, "technical_owner", None) or getattr(meta, "owner", "") or "").strip()


def has_business_owner(meta: Any) -> bool:
    return bool(_business_owner_text(meta))


def has_technical_owner(meta: Any) -> bool:
    return bool(_technical_owner_text(meta))


def has_intended_use(meta: Any) -> bool:
    return len(_intended_use_text(meta)) >= 50


def has_training_data_documented(meta: Any) -> bool:
    sources = getattr(meta, "training_data_sources", None) or []
    return bool(sources)


def risk_tier_set(meta: Any) -> bool:
    return bool(_tier_lower(meta))


def high_risk_has_human_oversight(meta: Any) -> bool:
    tier = _tier_lower(meta)
    if tier in ("high", "critical"):
        return bool(getattr(meta, "human_oversight_required", False))
    return True


def elevated_risk_has_fairness_evidence(meta: Any) -> bool:
    tier = _tier_lower(meta)
    if tier in ("high", "critical"):
        return getattr(meta, "fairness_results", None) is not None
    return True


def validation_review_recorded(meta: Any) -> bool:
    trail = getattr(meta, "audit_trail", None) or []
    reviewed = getattr(meta, "last_reviewed", None)
    return bool(trail) or reviewed is not None


def critical_has_documented_accuracy(meta: Any) -> bool:
    tier = _tier_lower(meta)
    if tier == "critical":
        return getattr(meta, "held_out_accuracy", None) is not None
    return True


def approval_not_rejected(meta: Any) -> bool:
    return _approval_lower(meta) != "rejected"


def approval_granted(meta: Any) -> bool:
    return _approval_lower(meta) == "approved"


def critical_has_monitoring_plan(meta: Any) -> bool:
    tier = _tier_lower(meta)
    if tier == "critical":
        return bool(getattr(meta, "monitoring_plan_documented", False))
    return True


def input_psi_within_tolerance(meta: Any) -> bool:
    psi = getattr(meta, "current_input_psi", None)
    if psi is None:
        return True
    return float(psi) < INPUT_PSI_ALERT_THRESHOLD


def output_psi_within_tolerance(meta: Any) -> bool:
    psi = getattr(meta, "current_output_psi", None)
    if psi is None:
        return True
    return float(psi) < OUTPUT_PSI_ALERT_THRESHOLD


DOCUMENTATION_CHECKS: List[RiskCheck] = [
    RiskCheck(
        "business_owner",
        "Business owner is assigned",
        has_business_owner,
        weight=1.0,
        category="documentation",
        severity="high",
    ),
    RiskCheck(
        "technical_owner",
        "Technical owner is assigned",
        has_technical_owner,
        weight=1.0,
        category="documentation",
        severity="high",
    ),
    RiskCheck(
        "intended_use",
        "Intended use is documented (>=50 chars)",
        has_intended_use,
        weight=0.8,
        category="documentation",
        severity="medium",
    ),
    RiskCheck(
        "training_data",
        "Training data sources are documented",
        has_training_data_documented,
        weight=1.2,
        category="documentation",
        severity="high",
    ),
]

RISK_TIER_CHECKS: List[RiskCheck] = [
    RiskCheck(
        "risk_tier_set",
        "Risk tier is classified",
        risk_tier_set,
        weight=2.0,
        category="risk_tier",
        severity="critical",
    ),
    RiskCheck(
        "oversight_for_high_risk",
        "High-risk models declare human oversight",
        high_risk_has_human_oversight,
        weight=1.5,
        category="risk_tier",
        severity="critical",
    ),
]

VALIDATION_CHECKS: List[RiskCheck] = [
    RiskCheck(
        "fairness_evidence_elevated_risk",
        "High/critical models record fairness evaluation results",
        elevated_risk_has_fairness_evidence,
        weight=1.8,
        category="validation",
        severity="high",
    ),
    RiskCheck(
        "validation_review_recorded",
        "Governance or validation review appears in metadata",
        validation_review_recorded,
        weight=1.0,
        category="validation",
        severity="medium",
    ),
    RiskCheck(
        "critical_accuracy_documented",
        "Critical-risk models document held-out accuracy",
        critical_has_documented_accuracy,
        weight=1.2,
        category="validation",
        severity="high",
    ),
]

APPROVAL_CHECKS: List[RiskCheck] = [
    RiskCheck(
        "approval_not_rejected",
        "Model is not in rejected approval state",
        approval_not_rejected,
        weight=2.0,
        category="approval",
        severity="critical",
    ),
    RiskCheck(
        "approval_granted",
        "Model approval status is approved for deployment",
        approval_granted,
        weight=1.0,
        category="approval",
        severity="medium",
    ),
]

MONITORING_CHECKS: List[RiskCheck] = [
    RiskCheck(
        "critical_monitoring_plan",
        "Critical models document a monitoring plan",
        critical_has_monitoring_plan,
        weight=1.5,
        category="monitoring",
        severity="high",
    ),
    RiskCheck(
        "input_psi_tolerance",
        "Input PSI below alert threshold when reported",
        input_psi_within_tolerance,
        weight=1.2,
        category="monitoring",
        severity="high",
    ),
    RiskCheck(
        "output_psi_tolerance",
        "Output PSI below alert threshold when reported",
        output_psi_within_tolerance,
        weight=1.0,
        category="monitoring",
        severity="medium",
    ),
]

ALL_DEFAULT_CHECKS: List[RiskCheck] = (
    DOCUMENTATION_CHECKS
    + RISK_TIER_CHECKS
    + VALIDATION_CHECKS
    + APPROVAL_CHECKS
    + MONITORING_CHECKS
)


def register_default_checks(engine: RiskScoringEngine) -> None:
    for check in ALL_DEFAULT_CHECKS:
        engine.register_check(check)


def build_default_engine() -> RiskScoringEngine:
    engine = RiskScoringEngine()
    register_default_checks(engine)
    return engine
