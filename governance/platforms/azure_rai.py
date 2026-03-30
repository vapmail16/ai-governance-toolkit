"""
Azure AI Foundry Responsible AI scorecard retrieval helper.
"""

from __future__ import annotations

from typing import Any, Dict

from governance.schema import GovernanceMetadata


def retrieve_azure_rai_scorecard(
    subscription_id: str,
    resource_group: str,
    workspace_name: str,
    job_name: str,
    metadata: GovernanceMetadata,
    ml_client: Any | None = None,
) -> Dict[str, Any]:
    """
    Retrieve Responsible AI insights metadata from Azure ML.
    """
    if ml_client is None:
        from azure.ai.ml import MLClient
        from azure.identity import DefaultAzureCredential

        ml_client = MLClient(
            DefaultAzureCredential(),
            subscription_id=subscription_id,
            resource_group_name=resource_group,
            workspace_name=workspace_name,
        )

    job = ml_client.jobs.get(job_name)
    outputs = getattr(job, "outputs", {}) or {}
    rai_output = outputs.get("responsible_ai_insights") if hasattr(outputs, "get") else None

    metadata.add_audit_entry(f"Azure AI Foundry RAI scorecard: job={job_name}")

    return {
        "job_name": job_name,
        "rai_output": rai_output,
        "job_status": getattr(job, "status", "unknown"),
    }
