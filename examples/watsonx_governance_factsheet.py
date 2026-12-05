"""Complete watsonx.governance factsheet example (Chapter 8).

Records a governed MLflow run in AI Factsheets, writes the governance
metadata as facts on the model asset, and exports the payload for audit.

Requirements:
    pip install ibm-aigov-facts-client mlflow scikit-learn
Environment:
    IBM_API_KEY            IBM Cloud API key
    WATSONX_PROJECT_ID     watsonx.ai project that holds the model asset
    WATSONX_MODEL_ASSET_ID model asset created when the model is stored
                           (for example with ibm-watsonx-ai)
"""

import os

import mlflow
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression

from governance.schema import GovernanceMetadata, RiskTier

TIER_NUMBER = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def tier_to_number(tier: RiskTier) -> int:
    return TIER_NUMBER[tier.value if hasattr(tier, "value") else tier]


def main() -> None:
    from ibm_aigov_facts_client import AIGovFactsClient

    facts_client = AIGovFactsClient(
        api_key=os.environ["IBM_API_KEY"],
        experiment_name="credit_default_classifier",
        container_type="project",
        container_id=os.environ["WATSONX_PROJECT_ID"],
        set_as_tracking_uri=True,   # MLflow runs are captured as facts
    )
    metadata = GovernanceMetadata(
        model_id="credit_default_classifier:v1",
        model_name="credit_default_classifier",
        owner="risk.analytics@bank.example",
        business_unit="retail_credit",
        risk_tier=RiskTier.HIGH,
    )
    X, y = make_classification(n_samples=500, random_state=7)
    with mlflow.start_run() as run:
        LogisticRegression(max_iter=200).fit(X, y)
    run_id = run.info.run_id

    model_asset_id = os.environ["WATSONX_MODEL_ASSET_ID"]
    facts_client.export_facts.export_payload(model_asset_id)
    facts_client.runs.log_metrics(run_id, {
        "governance.risk_tier_numeric": tier_to_number(metadata.risk_tier)})
    model = facts_client.assets.get_model(model_id=model_asset_id)
    model.set_custom_fact(fact_id="governance.owner", value=metadata.owner)
    print(f"facts recorded for {metadata.model_id} (run {run_id})")


if __name__ == "__main__":
    main()
