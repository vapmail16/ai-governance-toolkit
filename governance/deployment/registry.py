"""MLflow registry with governance tags, promotion gate, and rollback (Chapter 8)."""

from __future__ import annotations

import mlflow
from mlflow.tracking import MlflowClient

from governance.risk_engine import RiskCheck, RiskScoringEngine
from governance.schema import ApprovalStatus, GovernanceMetadata, RiskTier

_GOVERNANCE_FIELDS = ("risk_tier", "owner", "approval_status", "business_unit")


def _client(client=None) -> MlflowClient:
    return client or MlflowClient()


def _value(v):
    return getattr(v, "value", v)


def register_governed_model(model, model_name, metadata, client=None):
    """Register an AI model with governance metadata attached as registry tags."""
    client = _client(client)
    with mlflow.start_run() as run:
        mlflow.sklearn.log_model(model, name="model")
        mlflow.set_tag("governance.risk_tier", _value(metadata.risk_tier))
        mlflow.set_tag("governance.owner", metadata.owner)
        mlflow.set_tag("governance.approval_status", _value(metadata.approval_status))
    uri = f"runs:/{run.info.run_id}/model"
    result = mlflow.register_model(uri, model_name)
    tags = [(key, _value(getattr(metadata, key))) for key in _GOVERNANCE_FIELDS]
    # Compliance tags travel with the version so the gate can read them back.
    tags.append(("compliance_tags", ",".join(metadata.compliance_tags)))
    for key, val in tags:
        client.set_model_version_tag(model_name, result.version,
                                     f"governance.{key}", val)
    return result


def extract_governance_metadata(model_name, version, client=None):
    """Rebuild the governance record from the tags stored on a registry version."""
    client = _client(client)
    mv = client.get_model_version(model_name, version)
    tags = mv.tags
    return GovernanceMetadata(
        model_id=f"{model_name}:v{version}",
        model_name=model_name,
        owner=tags.get("governance.owner", "unassigned"),
        business_unit=tags.get("governance.business_unit", "unassigned"),
        risk_tier=RiskTier(tags.get("governance.risk_tier", "critical")),
        approval_status=ApprovalStatus(
            tags.get("governance.approval_status", "pending")),
        compliance_tags=[t for t in
                         tags.get("governance.compliance_tags", "").split(",") if t],
        audit_trail=[f"registered as version {version}"],
    )


def build_deployment_risk_engine() -> RiskScoringEngine:
    """The governance checks a model must clear before it may enter production."""
    engine = RiskScoringEngine()
    engine.register_check(RiskCheck(
        "has_owner", "A named accountable owner is recorded",
        lambda m: bool(m.owner and m.owner != "unassigned"), 1.0, "accountability"))
    engine.register_check(RiskCheck(
        "approved", "Model has cleared review",
        lambda m: m.approval_status == ApprovalStatus.APPROVED, 2.0, "process"))
    engine.register_check(RiskCheck(
        "risk_tier_set", "A risk tier has been assigned",
        lambda m: m.risk_tier is not None, 1.0, "classification"))
    engine.register_check(RiskCheck(
        "compliance_tagged", "At least one compliance obligation is mapped",
        lambda m: len(m.compliance_tags) > 0, 1.5, "compliance"))
    engine.register_check(RiskCheck(
        "audit_trail", "The model carries an audit trail",
        lambda m: len(m.audit_trail) > 0, 1.0, "auditability"))
    return engine


def promote_model(model_name, version, risk_engine, min_score=80, client=None,
                  verbose=True):
    """Gate promotion from Staging to Production on the governance risk score."""
    client = _client(client)
    metadata = extract_governance_metadata(model_name, version, client)
    result = risk_engine.evaluate(metadata)
    if result["passed"] and result["risk_score"] >= min_score:
        client.set_registered_model_alias(model_name, "production", version)
        client.set_model_version_tag(model_name, version, "stage", "Production")
        return True
    failed = [c["name"] for c in result["details"] if not c["passed"]]
    if verbose:
        print(f"BLOCKED {model_name} v{version} "
              f"(score {result['risk_score']}%, failing: {failed})")
    return False


def rollback(client, name, reason):
    """Move the production alias back to the previous version."""
    current = client.get_model_version_by_alias(name, "production")
    versions = sorted(int(v.version)
                      for v in client.search_model_versions(f"name='{name}'"))
    previous = max(v for v in versions if v < int(current.version))
    client.set_registered_model_alias(name, "production", str(previous))
    print(f"ROLLBACK from v{current.version} to v{previous} :: {reason}")
    return previous
