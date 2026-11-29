"""EU AI Act risk tier classifier (Chapter 4)."""

from __future__ import annotations

from typing import Any, Mapping

from governance.compliance.requirements import EUAIActRiskTier

HIGH_RISK_DOMAINS = {
    "credit_scoring",
    "employment",
    "education_access",
    "essential_public_services",
    "law_enforcement",
    "migration_control",
    "biometric_identification",
}

PROHIBITED_PRACTICES = {
    "social_scoring",
    "subliminal_manipulation",
    "real_time_biometric_public",
}

_DOMAIN_TAG_HINTS = {
    "FAIR_LENDING": "credit_scoring",
    "ECOA": "credit_scoring",
    "EU_AI_ACT_HIGH": "credit_scoring",
}


REQUIRED_ATTRIBUTES = ("domain", "practices", "interacts_with_people")


def classify(system: Mapping[str, Any]) -> EUAIActRiskTier:
    """
    Classify a system description into an EU AI Act risk tier.

    Decision aid only, not a legal determination. Confirm tier with accountable owners.
    The classifier refuses to guess: if domain, practices or interacts_with_people
    has not been recorded, it raises instead of returning MINIMAL, because the
    minimal tier carries no obligations at all. A recorded None or empty list
    counts as recorded.
    """
    unknown = [a for a in REQUIRED_ATTRIBUTES if a not in system]
    if unknown:
        raise ValueError(f"Needs review, attributes not recorded: {unknown}")
    practices = set(system.get("practices") or [])
    if practices & PROHIBITED_PRACTICES:
        return EUAIActRiskTier.PROHIBITED

    domain = system.get("domain")
    if not domain:
        for tag in system.get("compliance_tags") or []:
            if tag in _DOMAIN_TAG_HINTS:
                domain = _DOMAIN_TAG_HINTS[tag]
                break

    if domain in HIGH_RISK_DOMAINS:
        return EUAIActRiskTier.HIGH

    if system.get("interacts_with_people"):
        return EUAIActRiskTier.LIMITED

    return EUAIActRiskTier.MINIMAL
