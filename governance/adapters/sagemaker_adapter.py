"""AWS SageMaker adapter: Model Registry package plus Model Card (Chapter 3).

Requires: pip install boto3
"""

import json

import boto3

from governance.metadata import ModelMetadata


class SageMakerAdapter:
    def __init__(self, region: str):
        self.sm = boto3.client("sagemaker", region_name=region)

    def fetch_metadata(self, model_package_arn: str,
                       model_card_name: str) -> ModelMetadata:
        pkg = self.sm.describe_model_package(
            ModelPackageName=model_package_arn)
        card = self.sm.describe_model_card(
            ModelCardName=model_card_name)
        content = json.loads(card["Content"])
        return ModelMetadata(
            model_id=model_package_arn,
            model_name=pkg.get("ModelPackageDescription", ""),
            business_owner=content.get("business_details",
                                       {}).get("business_owner", ""),
            technical_owner=content.get("model_overview",
                                        {}).get("model_creator", ""),
            risk_tier=content.get("intended_uses",
                                  {}).get("risk_rating", "").lower() or None,
            intended_use=content.get("intended_uses",
                                     {}).get("purpose_of_model", ""),
            training_data_sources=content.get("training_details",
                                              {}).get("training_datasets", []),
            human_oversight_required=content.get("intended_uses",
                                                 {}).get("human_oversight", False),
            approval_status=pkg.get("ModelApprovalStatus",
                                    "PendingManualApproval").lower(),
        )
