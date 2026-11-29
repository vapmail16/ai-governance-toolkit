"""
IBM watsonx.governance fairness monitor (Chapter 2).

Uses the current OpenScale V2 SDK (ibm-watson-openscale 3.x):
IAM authentication and monitor_instances.create() with the FAIRNESS
monitor definition. favourable_class / unfavourable_class are IBM's own
parameter key names and must be spelled that way.
"""

from __future__ import annotations

from typing import Any

from governance.schema import GovernanceMetadata

FAIRNESS_PARAMETERS = {
    "features": [
        {"feature": "gender", "majority": ["male"], "minority": ["female"], "threshold": 0.8},
        {"feature": "age_band", "majority": ["26_to_55"], "minority": ["18_to_25"], "threshold": 0.8},
    ],
    "favourable_class": ["approved"],
    "unfavourable_class": ["rejected"],
    "min_records": 100,
}


def _subscription_target(subscription_id: str) -> Any:
    try:
        from ibm_watson_openscale.base_classes.watson_open_scale_v2 import Target
        from ibm_watson_openscale.supporting_classes.enums import TargetTypes

        return Target(target_type=TargetTypes.SUBSCRIPTION, target_id=subscription_id)
    except ImportError:  # SDK not installed: tests pass an injected client
        return {"target_type": "subscription", "target_id": subscription_id}


def configure_watsonx_fairness_monitor(
    api_key: str,
    wos_url: str,
    wos_id: str,
    data_mart_id: str,
    subscription_id: str,
    metadata: GovernanceMetadata,
    client: Any | None = None,
) -> Any:
    """
    Create a fairness monitor for a watsonx.governance (OpenScale) subscription.

    Threshold 0.8: the monitored group must receive favorable outcomes at
    80 percent or more of the reference group rate (four-fifths rule).
    """
    if client is None:
        from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
        from ibm_watson_openscale import APIClient

        client = APIClient(
            authenticator=IAMAuthenticator(apikey=api_key),
            service_url=wos_url,
            service_instance_id=wos_id,
        )

    monitor = client.monitor_instances.create(
        data_mart_id=data_mart_id,
        monitor_definition_id=client.monitor_definitions.MONITORS.FAIRNESS.ID,
        target=_subscription_target(subscription_id),
        parameters=FAIRNESS_PARAMETERS,
        background_mode=False,
    ).result

    metadata.add_audit_entry(
        f"watsonx.governance fairness monitor created: {monitor.metadata.id}"
    )
    return monitor
