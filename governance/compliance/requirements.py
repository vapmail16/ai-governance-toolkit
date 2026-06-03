"""Regulatory requirement model (Chapter 4)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class EUAIActRiskTier(str, Enum):
    """EU AI Act risk tiers (distinct from organizational RiskTier in schema.py)."""

    PROHIBITED = "prohibited"
    HIGH = "high"
    LIMITED = "limited"
    MINIMAL = "minimal"


@dataclass(frozen=True)
class RegulatoryRequirement:
    """Single obligation with controls and evidence crosswalk."""

    requirement_id: str
    framework: str
    reference: str
    title: str
    applies_to: tuple[EUAIActRiskTier, ...]
    required_controls: tuple[str, ...]
    evidence_types: tuple[str, ...]
