"""
Offline ingestion of Evidently-style drift exports without the Evidently SDK.

Supports a small documented JSON shape so teams can paste metrics from any tool.
"""

from __future__ import annotations

from typing import Any, Mapping, Optional

from governance.schema import GovernanceMetadata


def extract_from_evidently_like_export(payload: Mapping[str, Any]) -> dict[str, Optional[float]]:
    """
    Build kwargs fragment for GovernanceMetadata.model_copy(update=...).

    Recognized shapes:
    - Flat: {"input_psi": float, "output_psi": float}
    - Nested: {"metrics": {"dataset_drift": {"psi": ...}, "prediction_drift": {"psi": ...}}}
    """
    inp: Optional[float] = None
    out: Optional[float] = None

    if "input_psi" in payload:
        inp = float(payload["input_psi"])
    if "output_psi" in payload:
        out = float(payload["output_psi"])

    metrics = payload.get("metrics")
    if isinstance(metrics, dict):
        ds = metrics.get("dataset_drift")
        if isinstance(ds, dict) and "psi" in ds and inp is None:
            inp = float(ds["psi"])
        pred = metrics.get("prediction_drift")
        if isinstance(pred, dict) and "psi" in pred and out is None:
            out = float(pred["psi"])

    update: dict[str, Optional[float]] = {}
    if inp is not None:
        update["current_input_psi"] = inp
    if out is not None:
        update["current_output_psi"] = out
    return update


def merge_evidently_metrics_into_metadata(
    metadata: GovernanceMetadata,
    payload: Mapping[str, Any],
) -> GovernanceMetadata:
    patch = extract_from_evidently_like_export(payload)
    if not patch:
        return metadata
    return metadata.model_copy(update=patch)
