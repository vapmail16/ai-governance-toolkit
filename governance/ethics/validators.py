"""Per-criterion validators for ethical decisions (Chapter 5)."""

from __future__ import annotations

from typing import Any, Callable, Dict

PROHIBITED = {"race", "gender", "religion", "ethnicity", "disability"}


def check_no_prohibited_factors(decision: Dict[str, Any]) -> bool:
    used = set(decision.get("factors_used", []))
    return not (used & PROHIBITED)


def check_fairness(decision: Dict[str, Any], tolerance: float = 0.1) -> bool:
    return float(decision.get("fairness_gap", 0.0)) <= tolerance


def check_confidence(decision: Dict[str, Any], floor: float = 0.70) -> bool:
    return float(decision.get("confidence", 0.0)) >= floor


VALIDATORS: Dict[str, Callable[[Dict[str, Any]], bool]] = {
    "no_prohibited_factors": check_no_prohibited_factors,
    "fairness": check_fairness,
    "confidence": check_confidence,
}
