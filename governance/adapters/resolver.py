"""Resolve GovernanceMetadata for risk assessment across platforms."""

from __future__ import annotations

from typing import Any, Dict

from governance.adapters import mappings
from governance.registry import GovernanceRegistry
from governance.schema import GovernanceMetadata


def metadata_from_inline(inline: Dict[str, Any]) -> GovernanceMetadata:
    payload = mappings.merge_inline_metadata_defaults(inline)
    return GovernanceMetadata(**payload)


def metadata_from_registry(registry_path: str, model_id: str) -> GovernanceMetadata:
    registry = GovernanceRegistry(registry_path=registry_path)
    meta = registry.get_model(model_id)
    if meta is None:
        raise ValueError(f"Model '{model_id}' not found in registry {registry_path}")
    return meta


def resolve_metadata(config: Dict[str, Any], platform_override: str | None = None) -> GovernanceMetadata:
    """
    Build GovernanceMetadata from risk-assessment JSON configuration.

    Supported platforms: local (inline metadata), registry, watsonx, azure,
    sagemaker, vertex, mlflow.
    """
    platform = (platform_override or config.get("platform") or "local").lower()

    if platform == "local":
        inline = config.get("inline_metadata")
        if not isinstance(inline, dict):
            raise ValueError("local platform requires inline_metadata object")
        return metadata_from_inline(inline)

    if platform == "registry":
        rid = config.get("model_id")
        path = config.get("registry_path", "data/governance_registry.json")
        if not rid:
            raise ValueError("registry platform requires model_id")
        return metadata_from_registry(path, rid)

    if platform == "watsonx":
        block = config.get("watsonx") or {}
        facts = block.get("facts") or {}
        required = ("model_id", "model_name", "owner", "business_unit")
        missing = [k for k in required if not block.get(k)]
        if missing:
            raise ValueError(f"watsonx config missing: {', '.join(missing)}")
        return mappings.from_watsonx_facts(
            model_id=block["model_id"],
            model_name=block["model_name"],
            owner=block["owner"],
            business_unit=block["business_unit"],
            facts=facts,
        )

    if platform == "azure":
        block = config.get("azure") or {}
        required = ("model_id", "model_name", "owner", "business_unit", "tags")
        missing = [k for k in required if not block.get(k)]
        if missing:
            raise ValueError(f"azure config missing: {', '.join(missing)}")
        return mappings.from_azure_tags_and_properties(
            model_id=block["model_id"],
            model_name=block["model_name"],
            owner=block["owner"],
            business_unit=block["business_unit"],
            tags=block["tags"],
            properties=block.get("properties"),
        )

    if platform == "sagemaker":
        block = config.get("sagemaker") or {}
        pkg = block.get("model_package")
        if not isinstance(pkg, dict):
            raise ValueError("sagemaker platform requires sagemaker.model_package object")
        return mappings.from_sagemaker_model_package(pkg)

    if platform == "vertex":
        block = config.get("vertex") or {}
        required = ("model_id", "model_name", "owner", "business_unit", "labels")
        missing = [k for k in required if not block.get(k)]
        if missing:
            raise ValueError(f"vertex config missing: {', '.join(missing)}")
        return mappings.from_vertex_labels(
            model_id=block["model_id"],
            model_name=block["model_name"],
            owner=block["owner"],
            business_unit=block["business_unit"],
            labels=block["labels"],
            metadata=block.get("metadata"),
        )

    if platform == "mlflow":
        from governance.adapters.oss_adapter import fetch_mlflow_metadata

        block = config.get("mlflow") or {}
        return fetch_mlflow_metadata(
            tracking_uri=block.get("tracking_uri", "http://127.0.0.1:5000"),
            model_name=block["model_name"],
            version=str(block["version"]),
            owner=block.get("owner", "unknown@mlflow.local"),
            business_unit=block.get("business_unit", "unspecified"),
            evidently_input_psi=block.get("evidently_input_psi"),
            evidently_output_psi=block.get("evidently_output_psi"),
        )

    raise ValueError(f"Unsupported platform: {platform}")
