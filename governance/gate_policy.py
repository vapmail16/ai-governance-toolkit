"""
YAML-driven deployment gate limits by risk tier (Chapter 3).

No external services — load policy from a file in the repo or CI workspace.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import json
import sys

import yaml

from governance.schema import GovernanceMetadata


@dataclass(frozen=True)
class GateLimits:
    """Resolved thresholds for evaluate_gate."""

    min_score: float
    max_failed_checks: int
    max_label_chi2: Optional[float] = None
    review_score: float = 0.0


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
        review_score=float(merged.get("review_score", 0.0)),
    )


# The same thresholds as config/governance_gate.yaml, used when no YAML is given.
TIER_POLICY = {
    "critical": {"pass": 90, "review": 75, "max_failed": 0},
    "high":     {"pass": 85, "review": 70, "max_failed": 1},
    "medium":   {"pass": 80, "review": 60, "max_failed": 3},
    "low":      {"pass": 75, "review": 60, "max_failed": 4},
}


def gate_decision(result: Dict[str, Any], risk_tier: Any,
                  policy: Optional[Dict[str, Any]] = None) -> str:
    """Map an engine result to PASS, REVIEW_REQUIRED, or BLOCKED.

    A missing or unknown risk tier, or any critical failure, blocks outright.
    ``policy`` is a loaded gate YAML; without it TIER_POLICY applies.
    """
    tier = _tier_key(risk_tier) if risk_tier is not None else None
    if tier not in TIER_POLICY or result.get("critical_failures"):
        return "BLOCKED"
    if policy is not None:
        lim = resolve_gate_limits(policy, tier)
        pass_score, review_score, max_failed = lim.min_score, lim.review_score, lim.max_failed_checks
    else:
        p = TIER_POLICY[tier]
        pass_score, review_score, max_failed = p["pass"], p["review"], p["max_failed"]
    failed = sum(1 for d in result.get("details", []) if not d.get("passed"))
    if result["risk_score"] < review_score:
        return "BLOCKED"
    if result["risk_score"] < pass_score or failed > max_failed:
        return "REVIEW_REQUIRED"
    return "PASS"


if __name__ == "__main__":
    report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    decision = gate_decision(report, report.get("risk_tier"))
    print(f"Governance gate decision: {decision}")
    sys.exit(0 if decision == "PASS" else 1)
