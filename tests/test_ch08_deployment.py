"""Chapter 8 governed deployment: registry gate, rollback, contract, A/B, sign-off, serving."""

import logging
import warnings

import pytest

from governance.deployment import (
    build_ab_scenario, build_deployment_risk_engine, check_contract,
    deployment_signoff, extract_governance_metadata, governed_response,
    promote_model, register_governed_model, rollback, run_governed_ab_test)
from governance.schema import GovernanceMetadata, RiskTier


def _record(governed: bool) -> GovernanceMetadata:
    m = GovernanceMetadata(
        model_id="credit", model_name="credit",
        owner="risk@bank.example" if governed else "unassigned",
        business_unit="Retail", risk_tier=RiskTier.HIGH,
        compliance_tags=["SR_11-7"] if governed else [])
    m.submit_for_review(m.owner)
    if governed:
        m.approve("model.risk@bank.example")
    return m


@pytest.fixture
def registry(tmp_path):
    mlflow = pytest.importorskip("mlflow")
    sklearn = pytest.importorskip("sklearn.linear_model")
    from mlflow.tracking import MlflowClient

    warnings.filterwarnings("ignore")
    logging.getLogger("mlflow").setLevel(logging.ERROR)
    mlflow.set_tracking_uri(f"sqlite:///{tmp_path}/mlflow.db")
    mlflow.set_experiment("test-ch08")
    model = sklearn.LogisticRegression().fit([[0.0], [1.0], [0.1], [0.9]], [0, 1, 0, 1])
    yield MlflowClient(), model


def test_gate_promotes_governed_and_blocks_ungoverned(registry):
    client, model = registry
    engine = build_deployment_risk_engine()
    v1 = register_governed_model(model, "credit", _record(True), client).version
    v2 = register_governed_model(model, "credit", _record(False), client).version
    assert extract_governance_metadata("credit", v1, client).compliance_tags == ["SR_11-7"]
    assert promote_model("credit", v1, engine, 80, client)
    assert not promote_model("credit", v2, engine, 80, client, verbose=False)
    result = engine.evaluate(extract_governance_metadata("credit", v2, client))
    assert result["risk_score"] == 30.8
    assert str(client.get_model_version_by_alias("credit", "production").version) == str(v1)


def test_rollback_moves_alias_to_previous(registry, capsys):
    client, model = registry
    engine = build_deployment_risk_engine()
    for _ in range(2):
        v = register_governed_model(model, "credit", _record(True), client).version
        promote_model("credit", v, engine, 80, client)
    assert rollback(client, "credit", "drift") == 1
    assert str(client.get_model_version_by_alias("credit", "production").version) == "1"


def test_serving_loader_fails_closed(registry):
    pytest.importorskip("fastapi")
    from serve import load_governed_model

    client, model = registry
    v = register_governed_model(model, "credit", _record(False), client).version
    client.set_registered_model_alias("credit", "production", v)
    with pytest.raises(RuntimeError, match="no accountable owner"):
        load_governed_model(client, "credit")


def test_feature_contract():
    good = {"income": 1.0, "debt_to_income": 0.2, "months_employed": 3, "credit_lines": 1}
    assert check_contract(good) == []
    bad = {**good, "income": "1", "postcode": "X"}
    assert check_contract(bad) == ["income expected float", "unexpected field postcode"]
    env = governed_response({"source_system": "los"}, "approve",
                            {"model_id": "m", "risk_tier": "high", "owner": "o"})
    assert env["source_system"] == "los" and env["decided_at"].endswith("+00:00")


def test_governed_ab_test_matches_book():
    labels, champ, a, b = build_ab_scenario()
    assert run_governed_ab_test(champ, a, labels) == {
        "accuracy_gain": 0.0443, "approval_gap": 0.0122,
        "guardrail_passed": True, "verdict": "promote"}
    assert run_governed_ab_test(champ, b, labels)["verdict"] == "halt"


def test_signoff_matrix():
    assert deployment_signoff("high", {"model_owner": True, "business_owner": True})["missing"] \
        == ["model_risk"]
    assert deployment_signoff("low", {"model_owner": True})["cleared"]
