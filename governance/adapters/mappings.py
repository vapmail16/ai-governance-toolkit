"""
Normalize third-party governance payloads into GovernanceMetadata (Chapter 3).

Pure mapping helpers keep cloud SDK imports isolated in sibling modules.
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

from governance.schema import ApprovalStatus, GovernanceMetadata, RiskTier


class UnclassifiedModelError(ValueError):
    """Raised when a platform record carries no valid risk tier."""


def _risk_tier_from_value(raw: Any) -> RiskTier:
    """Map a platform risk tier; never default a missing one.

    A default such as medium would make an unclassified model look
    classified and slip past the critical risk_tier_set check. The model
    is refused instead and goes back for classification.
    """
    if isinstance(raw, RiskTier):
        return raw
    try:
        return RiskTier(str(raw).lower().strip())
    except ValueError:
        raise UnclassifiedModelError(
            f"Risk tier not classified (got {raw!r}); route the model to classification"
        ) from None


def _approval_from_value(raw: Any, default: ApprovalStatus = ApprovalStatus.PENDING) -> ApprovalStatus:
    if isinstance(raw, ApprovalStatus):
        return raw
    key = str(raw or "").lower().strip()
    normalized = key.replace("-", "_").replace(" ", "_")
    aliases = {
        "pendingmanualapproval": ApprovalStatus.PENDING,
        "pending": ApprovalStatus.PENDING,
        "under_review": ApprovalStatus.UNDER_REVIEW,
        "approved": ApprovalStatus.APPROVED,
        "rejected": ApprovalStatus.REJECTED,
    }
    return aliases.get(normalized, default)


def _split_csv(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return [part.strip() for part in str(value).split(",") if part.strip()]


def _bool_flag(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).lower() in {"true", "1", "yes", "y"}


def from_watsonx_facts(
    *,
    model_id: str,
    model_name: str,
    owner: str,
    business_unit: str,
    facts: Mapping[str, Any],
) -> GovernanceMetadata:
    """Map watsonx.governance-style facts into GovernanceMetadata."""
    return GovernanceMetadata(
        model_id=model_id,
        model_name=model_name,
        owner=owner,
        business_unit=business_unit,
        risk_tier=_risk_tier_from_value(facts.get("risk_tier")),
        description=str(facts.get("description") or facts.get("intended_use") or ""),
        intended_use=facts.get("intended_use"),
        business_owner=facts.get("business_owner"),
        technical_owner=facts.get("technical_owner"),
        training_data_sources=_split_csv(facts.get("training_data_sources")),
        human_oversight_required=_bool_flag(facts.get("oversight", facts.get("human_oversight_required"))),
        approval_status=_approval_from_value(facts.get("approval_status")),
        compliance_tags=_split_csv(facts.get("compliance_tags")),
        monitoring_plan_documented=_bool_flag(facts.get("monitoring_plan_documented")),
        current_input_psi=_optional_float(facts.get("current_input_psi")),
        current_output_psi=_optional_float(facts.get("current_output_psi")),
        held_out_accuracy=_optional_float(facts.get("held_out_accuracy")),
        fairness_results=facts.get("fairness_results"),
    )


def _optional_float(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def from_azure_tags_and_properties(
    *,
    model_id: str,
    model_name: str,
    owner: str,
    business_unit: str,
    tags: Mapping[str, str],
    properties: Optional[Mapping[str, str]] = None,
) -> GovernanceMetadata:
    props = properties or {}
    training_blob = props.get("training_data_sources", tags.get("training_data_sources", ""))
    return GovernanceMetadata(
        model_id=model_id,
        model_name=model_name,
        owner=owner,
        business_unit=business_unit,
        risk_tier=_risk_tier_from_value(tags.get("risk_tier")),
        description=str(tags.get("description") or tags.get("intended_use") or ""),
        intended_use=tags.get("intended_use"),
        business_owner=tags.get("business_owner"),
        technical_owner=tags.get("technical_owner"),
        training_data_sources=_split_csv(training_blob),
        human_oversight_required=_bool_flag(tags.get("oversight")),
        approval_status=_approval_from_value(tags.get("approval_status")),
        compliance_tags=_split_csv(tags.get("compliance_tags")),
        monitoring_plan_documented=_bool_flag(tags.get("monitoring_plan_documented")),
        current_input_psi=_optional_float(tags.get("current_input_psi")),
        current_output_psi=_optional_float(tags.get("current_output_psi")),
        held_out_accuracy=_optional_float(tags.get("held_out_accuracy")),
        fairness_results=None,
    )


def from_sagemaker_model_package(package: Mapping[str, Any]) -> GovernanceMetadata:
    """Map a SageMaker DescribeModelPackage-style response subset."""
    pkg = dict(package)
    content = pkg.get("ModelApprovalStatus") or pkg.get("model_approval_status")
    info = pkg.get("ModelPackageDescription") or pkg.get("model_package_description") or ""
    mc = pkg.get("ModelCard") or pkg.get("model_card") or {}
    intended = mc.get("model_overview", {}).get("model_description") if isinstance(mc, dict) else None
    intended_uses = mc.get("intended_uses", {}) if isinstance(mc, dict) else {}
    training_details = mc.get("training_details", {}) if isinstance(mc, dict) else {}
    datasets = training_details.get("training_datasets") or []
    training_sources = [str(d) for d in datasets] if isinstance(datasets, list) else _split_csv(datasets)

    model_id = str(pkg.get("ModelPackageName") or pkg.get("model_package_name") or pkg.get("ModelPackageArn", "model"))
    model_name = str(pkg.get("ModelPackageGroupName") or pkg.get("model_package_group_name") or model_id)

    return GovernanceMetadata(
        model_id=model_id,
        model_name=model_name,
        owner=str(pkg.get("business_owner") or pkg.get("owner") or "unknown@sagemaker.local"),
        business_unit=str(pkg.get("business_unit") or "unspecified"),
        risk_tier=_risk_tier_from_value(pkg.get("risk_tier")),
        description=str(info or intended or ""),
        intended_use=str(intended or "") or None,
        training_data_sources=training_sources,
        human_oversight_required=_bool_flag(intended_uses.get("human_oversight"))
        if isinstance(intended_uses, dict)
        else False,
        approval_status=_approval_from_value(content),
        compliance_tags=_split_csv(pkg.get("compliance_tags")),
        monitoring_plan_documented=_bool_flag(pkg.get("monitoring_plan_documented")),
    )


def from_vertex_labels(
    *,
    model_id: str,
    model_name: str,
    owner: str,
    business_unit: str,
    labels: Mapping[str, str],
    metadata: Optional[Mapping[str, str]] = None,
) -> GovernanceMetadata:
    meta = metadata or {}
    training_blob = meta.get("training_data_sources", labels.get("training_data_sources", ""))
    return GovernanceMetadata(
        model_id=model_id,
        model_name=model_name,
        owner=owner,
        business_unit=business_unit,
        risk_tier=_risk_tier_from_value(labels.get("risk_tier")),
        description=str(labels.get("description") or labels.get("intended_use") or ""),
        intended_use=labels.get("intended_use"),
        business_owner=labels.get("business_owner"),
        technical_owner=labels.get("technical_owner"),
        training_data_sources=_split_csv(training_blob),
        human_oversight_required=_bool_flag(labels.get("oversight")),
        approval_status=_approval_from_value(labels.get("approval_status")),
        compliance_tags=_split_csv(labels.get("compliance_tags")),
        monitoring_plan_documented=_bool_flag(labels.get("monitoring_plan_documented")),
        current_input_psi=_optional_float(labels.get("current_input_psi")),
        current_output_psi=_optional_float(labels.get("current_output_psi")),
        held_out_accuracy=_optional_float(labels.get("held_out_accuracy")),
    )


def merge_inline_metadata_defaults(data: Mapping[str, Any]) -> Dict[str, Any]:
    """Return a copy suitable for GovernanceMetadata(**merged)."""
    return dict(data)


def approval_from_mlflow_stage(stage: Optional[str]) -> ApprovalStatus:
    """Map MLflow model registry stage strings into ApprovalStatus."""
    s = (stage or "").lower().strip()
    if s in {"production", "production_ready", "production-ready"}:
        return ApprovalStatus.APPROVED
    if s in {"archived", "rejected"}:
        return ApprovalStatus.REJECTED
    return ApprovalStatus.UNDER_REVIEW
