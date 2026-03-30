"""
IBM watsonx.governance fairness monitor configuration helper.
"""

from __future__ import annotations

from typing import Any

from governance.schema import GovernanceMetadata


def configure_watsonx_fairness_monitor(
    wos_url: str,
    wos_id: str,
    subscription_id: str,
    metadata: GovernanceMetadata,
    client: Any | None = None,
) -> Any:
    """
    Configure fairness monitoring for a Watson OpenScale subscription.
    """
    if client is None:
        from ibm_watson_openscale import APIClient

        client = APIClient(service_url=wos_url, service_instance_id=wos_id)

    fairness_config = {
        "enabled": True,
        "parameters": {
            "features": [
                {
                    "feature": "gender",
                    "majority": ["male"],
                    "minority": ["female"],
                    "threshold": 0.8,
                },
                {
                    "feature": "age_band",
                    "majority": ["26_to_55"],
                    "minority": ["18_to_25"],
                    "threshold": 0.8,
                },
            ],
            "favourable_class": ["approved"],
            "unfavourable_class": ["rejected"],
        },
    }

    subscription = client.subscriptions.get(subscription_id)
    subscription.fairness_monitoring.enable(**fairness_config)

    metadata.add_audit_entry("watsonx.governance fairness monitor configured")
    return subscription
