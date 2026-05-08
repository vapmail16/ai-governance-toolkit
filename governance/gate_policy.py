"""
YAML-driven deployment gate limits by risk tier (Chapter 3).

No external services — load policy from a file in the repo or CI workspace.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

from governance.schema import GovernanceMetadata


@dataclass(frozen=True)
class GateLimits:
    """Resolved thresholds for evaluate_gate."""

    min_score: float
    max_failed_checks: int
    max_label_chi2: Optional[float] = None


def _tier_key(metadata_or_tier: Any) -> str:
    if isinstance(metadata_or_tier, GovernanceMetadata):
        t = metadata_or_tier.risk_tier
    else:
        t = metadata_or_tier
    if hasattr(t, "value"):
        return str(t.value).lower().strip()
    return str(t).lower().strip()


def load_gate_policy(path: Path | str) -> Dict[str, Any]:
    raw = Path(path).read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    if not isinstance(data, dict) or "defaults" not in data:
        raise ValueError("Gate policy YAML must be a mapping with a 'defaults' section")
    return data


def resolve_gate_limits(policy: Dict[str, Any], metadata_or_tier: Any) -> GateLimits:
    """
    Merge defaults with tier_overrides for the model's risk tier.
    """
    defaults = dict(policy["defaults"])
    tier = _tier_key(metadata_or_tier)
    overrides = (policy.get("tier_overrides") or {}).get(tier, {}) or {}
    merged = {**defaults, **overrides}
    max_chi2 = merged.get("max_label_chi2")
    if max_chi2 is not None:
        max_chi2 = float(max_chi2)
    return GateLimits(
        min_score=float(merged["min_score"]),
        max_failed_checks=int(merged["max_failed_checks"]),
        max_label_chi2=max_chi2,
    )
