"""IBM watsonx.governance adapter (Chapter 3).

Reads a model's custom facts from AI Factsheets with the ibm-aigov-facts-client
library (pip install ibm-aigov-facts-client).
"""

from ibm_aigov_facts_client import AIGovFactsClient

from governance.metadata import ModelMetadata


class WatsonxAdapter:
    def __init__(self, api_key: str, project_id: str):
        self.project_id = project_id
        self.client = AIGovFactsClient(
            api_key=api_key, experiment_name="governance-risk",
            container_type="project", container_id=project_id)

    def fetch_metadata(self, model_id: str) -> ModelMetadata:
        model = self.client.assets.get_model(
            model_id=model_id, container_type="project",
            container_id=self.project_id)
        facts = model.get_custom_facts() or {}
        return ModelMetadata(
            model_id=model_id,
            model_name=facts.get("name", ""),
            business_owner=facts.get("business_owner", ""),
            technical_owner=facts.get("technical_owner", ""),
            risk_tier=facts.get("risk_tier"),
            intended_use=facts.get("intended_use", ""),
            training_data_sources=facts.get("training_data_sources", []),
            human_oversight_required=facts.get("oversight", False),
            approval_status=facts.get("approval_status", "pending"),
        )
