"""
AI Governance Toolkit - Core Package

This package provides the foundational governance infrastructure for AI systems,
including metadata schemas, registries, risk engines, and compliance tools.
"""

from .schema import GovernanceMetadata, RiskTier, ApprovalStatus

__version__ = "0.1.0"

__all__ = [
    "GovernanceMetadata",
    "RiskTier",
    "ApprovalStatus",
]
