"""Tests for adapter mapping helpers."""

from governance.adapters.mappings import (
    approval_from_mlflow_stage,
    from_azure_tags_and_properties,
    from_sagemaker_model_package,
    from_vertex_labels,
    from_watsonx_facts,
)
from governance.schema import ApprovalStatus


def test_from_watsonx_facts_basic():
    meta = from_watsonx_facts(
        model_id="mid",
        model_name="mn",
        owner="o@x.com",
        business_unit="BU",
        facts={
            "risk_tier": "high",
            "intended_use": "High stakes scoring model with sufficient narrative length here.",
            "training_data_sources": ["lake.raw.training_v2"],
            "oversight": True,
            "approval_status": "approved",
            "fairness_results": {"dp": 0.9},
        },
    )
    assert meta.risk_tier == "high"
    assert meta.human_oversight_required is True
    assert meta.fairness_results == {"dp": 0.9}


def test_from_azure_tags():
    meta = from_azure_tags_and_properties(
        model_id="mid",
        model_name="mn",
        owner="o@x.com",
        business_unit="BU",
        tags={
            "risk_tier": "medium",
            "description": "Some description that is definitely longer than fifty characters total.",
            "oversight": "false",
            "approval_status": "approved",
            "training_data_sources": "one,two",
        },
    )
    assert len(meta.training_data_sources) == 2


def test_from_vertex_labels():
    meta = from_vertex_labels(
        model_id="mid",
        model_name="mn",
        owner="o@x.com",
        business_unit="BU",
        labels={
            "risk_tier": "low",
            "description": "Vertex demo description exceeding fifty characters easily achieved.",
            "approval_status": "approved",
            "training_data_sources": "dataset-x",
        },
    )
    assert meta.training_data_sources == ["dataset-x"]


def test_from_sagemaker_model_package_minimal():
    pkg = {
        "ModelPackageName": "pkg-name",
        "ModelPackageGroupName": "group",
        "ModelApprovalStatus": "Approved",
        "business_owner": "biz@x.com",
        "business_unit": "Risk",
        "risk_tier": "high",
        "model_card": {
            "model_overview": {"model_description": "Sagemaker narrative long enough for fifty chars requirement."},
            "intended_uses": {"human_oversight": True},
            "training_details": {"training_datasets": ["s3://bucket/train"]},
        },
    }
    meta = from_sagemaker_model_package(pkg)
    assert meta.human_oversight_required is True
    assert meta.approval_status == ApprovalStatus.APPROVED


def test_mlflow_stage_mapping():
    assert approval_from_mlflow_stage("Production") == ApprovalStatus.APPROVED
    assert approval_from_mlflow_stage("Staging") == ApprovalStatus.UNDER_REVIEW


def test_missing_risk_tier_is_never_defaulted():
    import pytest
    from governance.adapters.mappings import UnclassifiedModelError, _risk_tier_from_value

    for raw in (None, "", "unknown"):
        with pytest.raises(UnclassifiedModelError):
            _risk_tier_from_value(raw)
