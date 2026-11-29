"""
Governance Registry

A simple JSON-based registry for storing and retrieving governance metadata records.
In production environments, this would be replaced with a proper database backend,
but the interface remains the same.

The registry provides CRUD operations for governance metadata and persists
records to a JSON file for simplicity and portability.
"""

import json
import os
from pathlib import Path
from typing import List, Optional, Dict, Any
from .schema import GovernanceMetadata


class GovernanceRegistry:
    """
    JSON-based registry for AI model governance metadata.

    This registry stores GovernanceMetadata records in a JSON file and provides
    methods for creating, reading, updating, and listing models.
    """

    def __init__(self, registry_path: str = "data/governance_registry.json"):
        """
        Initialize the registry.

        Args:
            registry_path: Path to the JSON file storing governance records
        """
        self.registry_path = Path(registry_path)
        self._ensure_registry_exists()

    def _ensure_registry_exists(self) -> None:
        """Create the registry file and directory if they don't exist."""
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.registry_path.exists():
            self.registry_path.write_text("{}")

    def _load_registry(self) -> Dict[str, Any]:
        """Load the registry from disk."""
        with open(self.registry_path, "r") as f:
            return json.load(f)

    def _save_registry(self, data: Dict[str, Any]) -> None:
        """Save the registry to disk atomically.

        Writes to a temporary file, then swaps it in, so a crash never
        leaves a half-written registry.
        """
        tmp = self.registry_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, default=str))
        tmp.replace(self.registry_path)

    def register_model(self, metadata: GovernanceMetadata) -> None:
        """
        Register a new model in the governance registry.

        Args:
            metadata: GovernanceMetadata instance to register

        Raises:
            ValueError: If a model with the same ID already exists
        """
        registry = self._load_registry()

        if metadata.model_id in registry:
            raise ValueError(f"Model with ID '{metadata.model_id}' already exists")

        # Add initial audit entry
        if not metadata.audit_trail:
            metadata.add_audit_entry(f"Model registered by {metadata.owner}")

        registry[metadata.model_id] = metadata.model_dump()
        self._save_registry(registry)

    def get_model(self, model_id: str) -> Optional[GovernanceMetadata]:
        """
        Retrieve a model's governance metadata by ID.

        Args:
            model_id: Unique identifier of the model

        Returns:
            GovernanceMetadata instance if found, None otherwise
        """
        registry = self._load_registry()
        model_data = registry.get(model_id)

        if model_data is None:
            return None

        return GovernanceMetadata(**model_data)

    def update_model(self, metadata: GovernanceMetadata) -> None:
        """
        Update an existing model's governance metadata.

        Args:
            metadata: Updated GovernanceMetadata instance

        Raises:
            ValueError: If the model doesn't exist in the registry
        """
        registry = self._load_registry()

        if metadata.model_id not in registry:
            raise ValueError(f"Model with ID '{metadata.model_id}' not found")

        registry[metadata.model_id] = metadata.model_dump()
        self._save_registry(registry)

    def delete_model(self, model_id: str) -> None:
        """
        Delete a model from the registry.

        Args:
            model_id: Unique identifier of the model to delete

        Raises:
            ValueError: If the model doesn't exist in the registry
        """
        registry = self._load_registry()

        if model_id not in registry:
            raise ValueError(f"Model with ID '{model_id}' not found")

        del registry[model_id]
        self._save_registry(registry)

    def list_models(
        self,
        business_unit: Optional[str] = None,
        risk_tier: Optional[str] = None,
        approval_status: Optional[str] = None
    ) -> List[GovernanceMetadata]:
        """
        List all models in the registry with optional filtering.

        Args:
            business_unit: Filter by business unit (optional)
            risk_tier: Filter by risk tier (optional)
            approval_status: Filter by approval status (optional)

        Returns:
            List of GovernanceMetadata instances matching the filters
        """
        registry = self._load_registry()
        models = []

        for model_data in registry.values():
            metadata = GovernanceMetadata(**model_data)

            # Apply filters
            if business_unit and metadata.business_unit != business_unit:
                continue
            if risk_tier and metadata.risk_tier != risk_tier:
                continue
            if approval_status and metadata.approval_status != approval_status:
                continue

            models.append(metadata)

        return models

    def get_stats(self) -> Dict[str, Any]:
        """
        Get summary statistics about the governance registry.

        Returns:
            Dictionary containing counts and distributions
        """
        models = self.list_models()

        # Count by risk tier
        risk_distribution = {}
        for model in models:
            risk_distribution[model.risk_tier] = risk_distribution.get(model.risk_tier, 0) + 1

        # Count by approval status
        approval_distribution = {}
        for model in models:
            status = model.approval_status
            approval_distribution[status] = approval_distribution.get(status, 0) + 1

        # Count by business unit
        business_unit_distribution = {}
        for model in models:
            bu = model.business_unit
            business_unit_distribution[bu] = business_unit_distribution.get(bu, 0) + 1

        # Count high risk and critical models
        high_risk_count = sum(
            1 for m in models if m.risk_tier in ["high", "critical"]
        )

        # Count pending reviews
        pending_count = approval_distribution.get("pending", 0) + \
                       approval_distribution.get("under_review", 0)

        return {
            "total_models": len(models),
            "risk_distribution": risk_distribution,
            "approval_distribution": approval_distribution,
            "business_unit_distribution": business_unit_distribution,
            "high_risk_count": high_risk_count,
            "pending_reviews": pending_count,
        }
