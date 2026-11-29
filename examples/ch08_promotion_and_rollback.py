"""Chapter 8: governed registry, promotion gate, and rollback on a local MLflow store.

Run from the repository root:  python examples/ch08_promotion_and_rollback.py
"""

import logging
import sys
import tempfile
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

import mlflow  # noqa: E402
from mlflow.tracking import MlflowClient  # noqa: E402
from sklearn.datasets import make_classification  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402

from governance.deployment import (  # noqa: E402
    build_deployment_risk_engine, extract_governance_metadata,
    promote_model, register_governed_model, rollback)
from governance.schema import GovernanceMetadata, RiskTier  # noqa: E402

NAME = "credit_default_classifier"


def governed_record(approved: bool) -> GovernanceMetadata:
    m = GovernanceMetadata(
        model_id=NAME, model_name=NAME,
        owner="risk.analytics@bank.example" if approved else "unassigned",
        business_unit="Retail Lending", risk_tier=RiskTier.HIGH,
        compliance_tags=["EU_AI_Act_high_risk", "SR_11-7"] if approved else [])
    m.submit_for_review(m.owner)
    if approved:
        m.approve("model.risk@bank.example")
    return m


def main() -> None:
    store = tempfile.mkdtemp()
    mlflow.set_tracking_uri(f"sqlite:///{store}/mlflow.db")
    mlflow.set_experiment("ch08-governed-deployment")
    client = MlflowClient()

    X, y = make_classification(n_samples=2000, n_features=4, n_informative=3,
                               n_redundant=0, random_state=42)
    model = LogisticRegression(max_iter=500).fit(X, y)
    engine = build_deployment_risk_engine()

    print("=== Running the governed promotion gate (min score 80) ===")
    v1 = register_governed_model(model, NAME, governed_record(True), client).version
    v2 = register_governed_model(model, NAME, governed_record(False), client).version
    for version in (v1, v2):
        result = engine.evaluate(extract_governance_metadata(NAME, version, client))
        if promote_model(NAME, version, engine, 80, client, verbose=False):
            print(f"PROMOTED  {NAME} v{version} to Production "
                  f"(score {result['risk_score']}%)")
        else:
            failed = [d["name"] for d in result["details"] if not d["passed"]]
            print(f"BLOCKED   {NAME} v{version} (score {result['risk_score']}%, "
                  f"failing: {failed})")

    print()
    print("=== Deployment lifecycle ===")
    name = f"{NAME}_lifecycle"
    for _ in range(2):
        version = register_governed_model(model, name, governed_record(True), client).version
        print(f"registered v{version}")
        promote_model(name, version, engine, 80, client)
        print(f"promoted v{version} to production")
    print("drift metric (PSI) crosses 0.2 threshold three days after promotion")
    previous = rollback(client, name,
                        "population stability index 0.24 exceeds 0.2 threshold")
    alias = client.get_model_version_by_alias(name, "production").version
    assert int(alias) == previous
    print(f"production alias now points at v{alias} (rollback complete)")


if __name__ == "__main__":
    main()
