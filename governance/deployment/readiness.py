"""Deployment readiness and obligation checks used by the integrated lifecycle (Chapter 10)."""

from governance.risk_engine import RiskCheck, RiskScoringEngine
from governance.schema import ApprovalStatus


def build_readiness_engine() -> RiskScoringEngine:
    """Five equally weighted readiness checks drawn from the Chapter 8 gate."""
    engine = RiskScoringEngine()
    for name, desc, fn in [
        ("has_owner", "A named accountable owner is recorded",
         lambda m: bool(m.owner and m.owner != "unassigned")),
        ("approved", "Model has cleared review",
         lambda m: m.approval_status == ApprovalStatus.APPROVED),
        ("risk_tier_set", "A risk tier has been assigned",
         lambda m: m.risk_tier is not None),
        ("compliance_tagged", "At least one compliance obligation is mapped",
         lambda m: len(m.compliance_tags) > 0),
        ("audit_trail", "The model carries an audit trail",
         lambda m: len(m.audit_trail) > 0),
    ]:
        engine.register_check(RiskCheck(name, desc, fn, 1.0, "readiness"))
    return engine


def readiness_score(m) -> int:
    """Percentage of readiness checks the governance record passes."""
    return round(build_readiness_engine().evaluate(m)["risk_score"])


def obligations_met(m) -> bool:
    """True when obligations are mapped and the record has cleared review."""
    return bool(m.compliance_tags) and m.approval_status == ApprovalStatus.APPROVED
