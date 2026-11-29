"""Tests for the watsonx.governance compliance adapter (Chapter 4)."""

from types import SimpleNamespace

import pytest

from governance.compliance import ComplianceMapper
from governance.compliance.adapters import PlatformComplianceAdapter
from governance.compliance.watsonx_adapter import WatsonxComplianceAdapter, factsheet_facts_source

FACTS = {
    "credit-001": {
        "name": "retail-credit-scorer-v3",
        "owner": "priya.shah",
        "business_unit": "Retail Lending",
        "domain": "credit_scoring",
        "practices": "",
        "interacts_with_people": "true",
        "risk_tier": "high",
        "training_data_sources": "loans_2019_2024,bureau_feed",
        "held_out_accuracy": "0.91",
        "fairness_results": {"dpd": 0.04},
        "implemented_controls": "risk_register,periodic_risk_review",
        "available_evidence": "risk_assessment_report,review_log",
    }
}


def test_is_a_platform_adapter():
    assert issubclass(WatsonxComplianceAdapter, PlatformComplianceAdapter)


def test_controls_and_evidence_from_facts():
    adapter = WatsonxComplianceAdapter(FACTS.__getitem__)
    controls = adapter.fetch_controls("credit-001")
    evidence = adapter.fetch_evidence("credit-001")
    assert {"risk_register", "periodic_risk_review", "data_lineage",
            "bias_evaluation", "accuracy_evaluation"} <= controls
    assert {"risk_assessment_report", "review_log", "bias_report",
            "evaluation_report"} <= evidence
    assert "human_review" not in controls


def test_facts_fetched_once():
    calls = []

    def source(model_id):
        calls.append(model_id)
        return FACTS[model_id]

    adapter = WatsonxComplianceAdapter(source)
    adapter.fetch_controls("credit-001")
    adapter.fetch_evidence("credit-001")
    adapter.to_system_from_facts("credit-001")
    assert calls == ["credit-001"]


def test_system_feeds_compliance_mapper():
    system = WatsonxComplianceAdapter(FACTS.__getitem__).to_system_from_facts("credit-001")
    assert system["domain"] == "credit_scoring"
    result = ComplianceMapper().assess(system)
    assert result["tier"] == "high"
    assert 0 <= result["compliance_score"] <= 100


def test_factsheet_facts_source_uses_facts_client():
    model = SimpleNamespace(get_custom_facts=lambda: {"domain": "credit_scoring"})
    seen = {}

    def get_model(**kwargs):
        seen.update(kwargs)
        return model

    client = SimpleNamespace(assets=SimpleNamespace(get_model=get_model))
    source = factsheet_facts_source(client, container_type="space", container_id="sp-1")
    assert source("m-42") == {"domain": "credit_scoring"}
    assert seen == {"model_id": "m-42", "container_type": "space", "container_id": "sp-1"}


def test_unclassified_factsheet_is_refused():
    from governance.adapters.mappings import UnclassifiedModelError

    adapter = WatsonxComplianceAdapter(lambda _id: None)
    with pytest.raises(UnclassifiedModelError):
        adapter.fetch_controls("unknown")
