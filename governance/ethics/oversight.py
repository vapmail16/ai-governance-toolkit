"""Human oversight model selection (Chapter 5)."""

from __future__ import annotations

from enum import Enum

from governance.compliance.requirements import EUAIActRiskTier  # Chapter 4 tiers


class Oversight(Enum):
    IN_THE_LOOP = "human_in_the_loop"    # human acts before the decision stands
    ON_THE_LOOP = "human_on_the_loop"    # human monitors and can intervene
    IN_COMMAND = "human_in_command"      # human sets policy, system runs


def oversight_mode(risk_tier: EUAIActRiskTier, verdict: str) -> Oversight:
    """Select the oversight model from risk tier and ethical verdict.

    Takes the Chapter 4 EUAIActRiskTier enum. An unrecognized tier is
    rejected, a prohibited system cannot be deployed, and anything outside
    the explicit cases defaults to human-in-the-loop oversight.
    """
    if not isinstance(risk_tier, EUAIActRiskTier):
        raise ValueError(f"Unknown risk tier: {risk_tier!r}")
    if risk_tier is EUAIActRiskTier.PROHIBITED:
        raise ValueError("Prohibited systems cannot be deployed")
    if risk_tier is EUAIActRiskTier.HIGH or verdict in ("review", "block"):
        return Oversight.IN_THE_LOOP
    if risk_tier is EUAIActRiskTier.LIMITED:
        return Oversight.ON_THE_LOOP
    if risk_tier is EUAIActRiskTier.MINIMAL and verdict == "allow":
        return Oversight.IN_COMMAND
    return Oversight.IN_THE_LOOP   # anything unexpected gets a human
