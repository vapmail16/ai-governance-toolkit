"""
Chapter 2 explainability helpers.

Primary flow uses SHAP when available. A deterministic linear fallback is
provided for environments where SHAP or model-specific explainers are unavailable.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Mapping, Sequence
from uuid import uuid4

from governance.schema import GovernanceMetadata

try:
    import shap

    SHAP_AVAILABLE = True
except Exception:  # pragma: no cover - exercised only when shap unavailable
    SHAP_AVAILABLE = False


def _flatten_coefficients(model: Any, feature_count: int) -> list[float]:
    if hasattr(model, "coef_"):
        coef = model.coef_
        if isinstance(coef, (list, tuple)) and coef and isinstance(coef[0], (list, tuple)):
            coef = coef[0]
        return [float(coef[i]) for i in range(feature_count)]

    if hasattr(model, "feature_importances_"):
        return [float(model.feature_importances_[i]) for i in range(feature_count)]

    return [1.0 for _ in range(feature_count)]


def explain_prediction(
    model: Any,
    X_instance: Sequence[Sequence[float]],
    feature_names: Sequence[str],
    metadata: GovernanceMetadata,
    output_dir: str | Path = "governance/explanations",
) -> Dict[str, Any]:
    """
    Produce a feature-level explanation for a single prediction.
    """
    if not X_instance:
        raise ValueError("X_instance must contain at least one row")

    row = list(X_instance[0])
    if len(row) != len(feature_names):
        raise ValueError("feature_names length must match X_instance feature count")

    explanation: Dict[str, Any]
    backend = "fallback"

    if SHAP_AVAILABLE:
        try:
            explainer = shap.TreeExplainer(model)
            shap_values = explainer.shap_values([row])
            expected_value = explainer.expected_value

            if hasattr(shap_values, "tolist"):
                shap_values = shap_values.tolist()

            # Normalize common SHAP return shapes to a 1D vector for one instance.
            if isinstance(shap_values, list) and shap_values and isinstance(shap_values[0], list):
                if shap_values and shap_values[0] and isinstance(shap_values[0][0], list):
                    shap_vector = [float(v) for v in shap_values[0][0]]
                else:
                    shap_vector = [float(v) for v in shap_values[0]]
            else:
                shap_vector = [float(v) for v in shap_values]

            base_value = (
                float(expected_value[0]) if isinstance(expected_value, (list, tuple)) else float(expected_value)
            )

            explanation = {
                "base_value": base_value,
                "features": {
                    name: {"value": float(row[i]), "shap_value": float(shap_vector[i])}
                    for i, name in enumerate(feature_names)
                },
            }
            backend = "shap"
        except Exception:
            coefficients = _flatten_coefficients(model, len(feature_names))
            shap_like_values = [float(row[i]) * coefficients[i] for i in range(len(feature_names))]
            explanation = {
                "base_value": 0.0,
                "features": {
                    name: {"value": float(row[i]), "shap_value": float(shap_like_values[i])}
                    for i, name in enumerate(feature_names)
                },
            }
    else:
        coefficients = _flatten_coefficients(model, len(feature_names))
        shap_like_values = [float(row[i]) * coefficients[i] for i in range(len(feature_names))]
        explanation = {
            "base_value": 0.0,
            "features": {
                name: {"value": float(row[i]), "shap_value": float(shap_like_values[i])}
                for i, name in enumerate(feature_names)
            },
        }

    top_feature = max(
        explanation["features"],
        key=lambda key: abs(explanation["features"][key]["shap_value"]),
    )

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    artifact_name = (
        f"{metadata.model_id}_{datetime.now().strftime('%Y%m%dT%H%M%S')}_{uuid4().hex[:8]}.json"
    )
    artifact_path = output_path / artifact_name
    artifact_path.write_text(json.dumps(explanation, indent=2))

    explanation["explanation_reference"] = str(artifact_path)
    explanation["backend"] = backend
    metadata.explanation_references.append(str(artifact_path))

    metadata.add_audit_entry(
        f"SHAP: top_feature={top_feature} base={explanation['base_value']:.3f}"
    )
    return explanation


def generate_adverse_action_notice(explanation: Mapping[str, Any]) -> Dict[str, Any]:
    """
    Return top three negative feature contributors for adverse action reporting.
    """
    features = explanation["features"]
    negative_features = {
        name: values for name, values in features.items() if float(values["shap_value"]) < 0.0
    }

    top_three = sorted(
        negative_features.keys(),
        key=lambda name: float(negative_features[name]["shap_value"]),
    )[:3]

    return {
        "primary_reasons": top_three,
        "explanation_reference": "See governance/explanations/ directory",
    }
