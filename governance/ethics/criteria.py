"""Ethical criteria definitions (Chapter 5)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EthicalCriterion:
    criterion_id: str
    description: str
    weight: int
    blocking: bool


CRITERIA = [
    EthicalCriterion(
        "no_prohibited_factors",
        "Decision must not rely on a prohibited attribute",
        40,
        True,
    ),
    EthicalCriterion(
        "fairness",
        "Group fairness gap must stay within tolerance",
        30,
        False,
    ),
    EthicalCriterion(
        "confidence",
        "Model confidence must clear the minimum floor",
        30,
        False,
    ),
]
