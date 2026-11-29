"""Microsoft Foundry (Azure AI Foundry) adapter (Chapter 3).

Requires: pip install azure-ai-ml azure-identity
"""

from azure.ai.ml import MLClient
from azure.identity import DefaultAzureCredential

from governance.metadata import ModelMetadata


class AzureFoundryAdapter:
    def __init__(self, subscription_id: str,
                 resource_group: str, workspace: str):
        self.client = MLClient(
            DefaultAzureCredential(),
            subscription_id, resource_group, workspace
        )

    def fetch_metadata(self, model_name: str,
                       version: str) -> ModelMetadata:
        model = self.client.models.get(name=model_name, version=version)
        tags = model.tags or {}
        props = model.properties or {}
        return ModelMetadata(
            model_id=f"{model_name}:{version}",
            model_name=model_name,
            business_owner=tags.get("business_owner", ""),
            technical_owner=tags.get("technical_owner", ""),
            risk_tier=tags.get("risk_tier"),
            intended_use=props.get("intended_use", ""),
            training_data_sources=
                props.get("training_data_sources", "").split(","),
            human_oversight_required=
                tags.get("oversight", "false").lower() == "true",
            approval_status=tags.get("approval_status", "pending"),
        )
