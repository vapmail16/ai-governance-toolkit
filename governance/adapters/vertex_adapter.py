"""Google Vertex AI Model Registry adapter (Chapter 3).

Requires: pip install google-cloud-aiplatform
"""

from google.cloud import aiplatform

from governance.metadata import ModelMetadata


class VertexAIAdapter:
    def __init__(self, project: str, location: str):
        aiplatform.init(project=project, location=location)

    def fetch_metadata(self, model_resource_name: str) -> ModelMetadata:
        model = aiplatform.Model(model_name=model_resource_name)
        labels = model.labels or {}
        meta = (model.gca_resource.metadata or {}) if hasattr(
            model.gca_resource, "metadata") else {}
        return ModelMetadata(
            model_id=model.resource_name,
            model_name=model.display_name,
            business_owner=labels.get("business_owner", ""),
            technical_owner=labels.get("technical_owner", ""),
            risk_tier=labels.get("risk_tier"),
            intended_use=meta.get("intended_use", ""),
            training_data_sources=meta.get(
                "training_data_sources", "").split(","),
            human_oversight_required=
                labels.get("oversight", "false").lower() == "true",
            approval_status=labels.get("approval_status", "pending"),
        )
