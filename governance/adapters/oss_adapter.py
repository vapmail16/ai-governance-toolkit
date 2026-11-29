"""Optional MLflow + Evidently wiring for platform-independent metadata."""

from __future__ import annotations

from typing import Any, Dict, Optional

import mlflow
from mlflow.tracking import MlflowClient

from . import mappings
from governance.schema import GovernanceMetadata


def fetch_mlflow_metadata(
    *,
    tracking_uri: str,
    model_name: str,
    version: str,
    owner: str,
    business_unit: str,
    evidently_input_psi: Optional[float] = None,
    evidently_output_psi: Optional[float] = None,
) -> GovernanceMetadata:
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient()
    mv = client.get_model_version(model_name, version)
    run = client.get_run(mv.run_id)
    tags: Dict[str, Any] = {**(mv.tags or {}), **(run.data.tags or {})}
    params = run.data.params or {}
    training_blob = params.get("training_data_sources", "") or tags.get("training_data_sources", "")
    training_sources = mappings._split_csv(training_blob)

    return GovernanceMetadata(
        model_id=f"{model_name}:{version}",
        model_name=model_name,
        owner=owner,
        business_unit=business_unit,
        risk_tier=mappings._risk_tier_from_value(tags.get("risk_tier")),
        description=str(params.get("intended_use") or tags.get("description") or ""),
        intended_use=params.get("intended_use"),
        business_owner=tags.get("business_owner"),
        technical_owner=tags.get("technical_owner"),
        training_data_sources=training_sources,
        human_oversight_required=mappings._bool_flag(tags.get("oversight")),
        approval_status=mappings.approval_from_mlflow_stage(getattr(mv, "current_stage", None)),
        current_input_psi=evidently_input_psi,
        current_output_psi=evidently_output_psi,
        compliance_tags=mappings._split_csv(tags.get("compliance_tags")),
        monitoring_plan_documented=mappings._bool_flag(tags.get("monitoring_plan_documented")),
        held_out_accuracy=mappings._optional_float(params.get("held_out_accuracy")),
    )


class MLflowEvidentlyAdapter:
    """Book-facing MLflow + Evidently adapter returning ModelMetadata (Chapter 3)."""

    def __init__(self, mlflow_tracking_uri: str):
        mlflow.set_tracking_uri(mlflow_tracking_uri)
        self.client = MlflowClient()

    def fetch_metadata(self, model_name: str,
                       version: str,
                       evidently_drift_score: float = None):
        from governance.metadata import ModelMetadata

        mv = self.client.get_model_version(model_name, version)
        run = self.client.get_run(mv.run_id)
        tags = {**(mv.tags or {}), **(run.data.tags or {})}
        params = run.data.params or {}
        return ModelMetadata(
            model_id=f"{model_name}:{version}",
            model_name=model_name,
            business_owner=tags.get("business_owner", ""),
            technical_owner=tags.get("technical_owner", ""),
            risk_tier=tags.get("risk_tier"),
            intended_use=params.get("intended_use", ""),
            training_data_sources=params.get(
                "training_data_sources", "").split(","),
            human_oversight_required=
                tags.get("oversight", "false").lower() == "true",
            # MLflow 3 deprecates stages; an approval tag takes precedence.
            approval_status=tags.get(
                "approval_status", str(mv.current_stage or "pending")).lower(),
            current_drift_score=evidently_drift_score,
        )
