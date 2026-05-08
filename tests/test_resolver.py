"""Tests for governance.adapters.resolver."""

import json

import pytest

from governance.adapters.resolver import metadata_from_inline, resolve_metadata
from governance.registry import GovernanceRegistry
from governance.schema import ApprovalStatus, GovernanceMetadata, RiskTier


def test_resolve_local_inline_minimal():
    cfg = {
        "platform": "local",
        "inline_metadata": {
            "model_id": "r1",
            "model_name": "Inline",
            "owner": "o@x.com",
            "business_unit": "BU",
            "risk_tier": "low",
            "approval_status": "approved",
            "description": "Narrative long enough for chapter three checks to pass easily here.",
            "training_data_sources": ["ds"],
            "audit_trail": ["init"],
        },
    }
    meta = resolve_metadata(cfg)
    assert meta.model_id == "r1"


def test_resolve_registry_hits_json_file(tmp_path):
    reg_path = tmp_path / "reg.json"
    reg = GovernanceRegistry(registry_path=str(reg_path))
    model = GovernanceMetadata(
        model_id="stored-model",
        model_name="Stored",
        owner="o@x.com",
        business_unit="BU",
        risk_tier=RiskTier.MEDIUM,
        approval_status=ApprovalStatus.APPROVED,
        description="Stored model narrative exceeding fifty characters for documentation checks.",
        training_data_sources=["lake.curated.v1"],
        audit_trail=["seed"],
    )
    reg.register_model(model)

    cfg = {
        "platform": "registry",
        "registry_path": str(reg_path),
        "model_id": "stored-model",
    }
    loaded = resolve_metadata(cfg)
    assert loaded.model_id == "stored-model"
    assert loaded.training_data_sources == ["lake.curated.v1"]


def test_resolve_unknown_platform_errors():
    with pytest.raises(ValueError, match="Unsupported platform"):
        resolve_metadata({"platform": "unknown"})


def test_metadata_from_inline_roundtrip_dict():
    raw = {
        "model_id": "z",
        "model_name": "Z",
        "owner": "o@c.com",
        "business_unit": "BU",
        "risk_tier": "medium",
        "description": "Describe " * 10,
        "training_data_sources": ["a"],
        "audit_trail": ["x"],
    }
    m1 = metadata_from_inline(raw)
    m2 = GovernanceMetadata(**json.loads(m1.model_dump_json()))
    assert m2.model_id == "z"
