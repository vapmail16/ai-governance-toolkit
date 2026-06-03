"""Platform compliance adapters (Chapter 4)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Set

from governance.compliance.metadata_bridge import infer_controls_and_evidence, system_context_from_metadata
from governance.schema import GovernanceMetadata


class PlatformComplianceAdapter(ABC):
    """Read governance metadata from a model platform into the common compliance shape."""

    @abstractmethod
    def fetch_controls(self, model_id: str) -> Set[str]:
        """Return control identifiers recorded for the model."""

    @abstractmethod
    def fetch_evidence(self, model_id: str) -> Set[str]:
        """Return evidence identifiers available for the model."""

    def to_system(self, model_id: str, name: str, domain: str | None, **extra: Any) -> Dict[str, Any]:
        return {
            "name": name or model_id,
            "domain": domain,
            "implemented_controls": sorted(self.fetch_controls(model_id)),
            "available_evidence": sorted(self.fetch_evidence(model_id)),
            **extra,
        }


class LocalMetadataAdapter(PlatformComplianceAdapter):
    """Adapter backed by in-memory GovernanceMetadata (no external platform)."""

    def __init__(self, metadata: GovernanceMetadata):
        self._metadata = metadata
        self._controls, self._evidence = infer_controls_and_evidence(metadata)

    def fetch_controls(self, model_id: str) -> Set[str]:
        if model_id != self._metadata.model_id:
            raise ValueError(f"Adapter bound to {self._metadata.model_id}, not {model_id}")
        return set(self._controls)

    def fetch_evidence(self, model_id: str) -> Set[str]:
        if model_id != self._metadata.model_id:
            raise ValueError(f"Adapter bound to {self._metadata.model_id}, not {model_id}")
        return set(self._evidence)

    def to_system_from_metadata(self) -> Dict[str, Any]:
        return system_context_from_metadata(self._metadata)
