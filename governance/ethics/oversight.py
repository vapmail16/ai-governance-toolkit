"""Human oversight model selection (Chapter 5)."""

from __future__ import annotations

from enum import Enum


class Oversight(Enum):
    IN_THE_LOOP = "human_in_the_loop"
    ON_THE_LOOP = "human_on_the_loop"
    IN_COMMAND = "human_in_command"


def oversight_mode(risk_tier: str, verdict: str) -> Oversight:
    """Select oversight model from EU AI Act-style risk tier and ethical verdict."""
    if risk_tier == "high" or verdict in ("review", "block"):
        return Oversight.IN_THE_LOOP
    if risk_tier == "limited":
        return Oversight.ON_THE_LOOP
    return Oversight.IN_COMMAND
