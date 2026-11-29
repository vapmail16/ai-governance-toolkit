"""Chapter 3 book adapters: each normalizes a vendor record into ModelMetadata."""

import importlib
import json
import sys
import types
from types import SimpleNamespace

import pytest

from governance.default_checks import build_default_engine
from governance.metadata import ModelMetadata


def _install(monkeypatch, name, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    monkeypatch.setitem(sys.modules, name, module)
    return module


def _fresh(module_name):
    sys.modules.pop(module_name, None)
    return importlib.import_module(module_name)


def test_model_metadata_normalizes_tier_and_sources():
    m = ModelMetadata(model_id="m", risk_tier=" High ", training_data_sources=["a", "", " "])
    assert m.risk_tier == "high"
    assert m.training_data_sources == ["a"]
    assert ModelMetadata(model_id="m", risk_tier="").risk_tier is None


def test_watsonx_adapter_reads_custom_facts(monkeypatch):
    facts = {"name": "Credit", "business_owner": "a", "technical_owner": "b",
             "risk_tier": "high", "intended_use": "x" * 60,
             "training_data_sources": ["cos://loans"], "oversight": True,
             "approval_status": "approved"}
    calls = {}

    class FakeClient:
        def __init__(self, **kwargs):
            calls["init"] = kwargs
            self.assets = SimpleNamespace(get_model=self._get_model)

        def _get_model(self, **kwargs):
            calls["get_model"] = kwargs
            return SimpleNamespace(get_custom_facts=lambda: facts)

    _install(monkeypatch, "ibm_aigov_facts_client", AIGovFactsClient=FakeClient)
    adapter = _fresh("governance.adapters.watsonx_adapter").WatsonxAdapter("key", "proj")
    m = adapter.fetch_metadata("model-1")
    assert calls["get_model"] == {"model_id": "model-1", "container_type": "project",
                                  "container_id": "proj"}
    assert m.risk_tier == "high" and m.human_oversight_required
    assert build_default_engine().evaluate(m)["critical_failures"] == []


def test_watsonx_adapter_leaves_missing_tier_unset(monkeypatch):
    class FakeClient:
        def __init__(self, **kwargs):
            self.assets = SimpleNamespace(
                get_model=lambda **k: SimpleNamespace(get_custom_facts=lambda: None))

    _install(monkeypatch, "ibm_aigov_facts_client", AIGovFactsClient=FakeClient)
    m = _fresh("governance.adapters.watsonx_adapter").WatsonxAdapter("k", "p").fetch_metadata("x")
    assert m.risk_tier is None
    assert "risk_tier_set" in build_default_engine().evaluate(m)["critical_failures"]


def test_azure_adapter_reads_tags_and_properties(monkeypatch):
    model = SimpleNamespace(tags={"business_owner": "a", "risk_tier": "medium",
                                  "oversight": "TRUE", "approval_status": "approved"},
                            properties={"training_data_sources": "s1,s2"})

    class FakeMLClient:
        def __init__(self, *args):
            self.models = SimpleNamespace(get=lambda name, version: model)

    _install(monkeypatch, "azure", ai=None)
    _install(monkeypatch, "azure.ai", ml=None)
    _install(monkeypatch, "azure.ai.ml", MLClient=FakeMLClient)
    _install(monkeypatch, "azure.identity", DefaultAzureCredential=lambda: None)
    m = _fresh("governance.adapters.azure_adapter").AzureFoundryAdapter("s", "g", "w") \
        .fetch_metadata("credit", "3")
    assert m.model_id == "credit:3" and m.risk_tier == "medium"
    assert m.training_data_sources == ["s1", "s2"] and m.human_oversight_required


def test_sagemaker_adapter_reads_model_card(monkeypatch):
    card = {"business_details": {"business_owner": "a"},
            "model_overview": {"model_creator": "b"},
            "intended_uses": {"risk_rating": "High", "purpose_of_model": "credit",
                              "human_oversight": True},
            "training_details": {"training_datasets": ["s3://x"]}}
    sm = SimpleNamespace(
        describe_model_package=lambda **k: {"ModelPackageDescription": "Credit",
                                            "ModelApprovalStatus": "Approved"},
        describe_model_card=lambda **k: {"Content": json.dumps(card)})
    _install(monkeypatch, "boto3", client=lambda *a, **k: sm)
    m = _fresh("governance.adapters.sagemaker_adapter").SageMakerAdapter("eu-west-2") \
        .fetch_metadata("arn:pkg", "card")
    assert (m.risk_tier, m.approval_status, m.technical_owner) == ("high", "approved", "b")


def test_vertex_adapter_reads_labels(monkeypatch):
    fake = SimpleNamespace(
        resource_name="projects/p/models/1", display_name="Credit",
        labels={"risk_tier": "low", "oversight": "false"},
        gca_resource=SimpleNamespace(metadata={"training_data_sources": "bq://t"}))
    aiplatform = SimpleNamespace(init=lambda **k: None, Model=lambda model_name: fake)
    _install(monkeypatch, "google", cloud=None)
    _install(monkeypatch, "google.cloud", aiplatform=aiplatform)
    m = _fresh("governance.adapters.vertex_adapter").VertexAIAdapter("p", "europe-west2") \
        .fetch_metadata("projects/p/models/1")
    assert m.risk_tier == "low" and m.training_data_sources == ["bq://t"]


def test_risk_report_generator_renders_markdown():
    from governance.reporting import RiskReportGenerator

    m = ModelMetadata(model_id="m1", model_name="Credit")
    md = RiskReportGenerator().generate_markdown(m, build_default_engine().evaluate(m))
    assert md.startswith("# Governance risk report: Credit")
    assert "risk_tier_set" in md
