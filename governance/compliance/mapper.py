"""Compliance mapping engine (Chapter 4)."""

from __future__ import annotations

from typing import Any, Dict, Mapping

from governance.compliance.classifier import classify
from governance.compliance.gap_analysis import analyze
from governance.compliance.registry import requirements_for
from governance.compliance.requirements import EUAIActRiskTier


class ComplianceMapper:
    """Classify a system, select its obligations, and report gaps."""

    def assess(self, system: Mapping[str, Any]) -> Dict[str, Any]:
        tier = classify(system)
        if tier in (EUAIActRiskTier.MINIMAL, EUAIActRiskTier.PROHIBITED):
            requirements = []
        else:
            requirements = requirements_for(tier)

        implemented = set(system.get("implemented_controls") or [])
        evidence = set(system.get("available_evidence") or [])
        findings = analyze(requirements, implemented, evidence)
        satisfied = sum(1 for f in findings if f.status == "satisfied")
        score = round(100 * satisfied / len(findings)) if findings else 100
        if tier == EUAIActRiskTier.PROHIBITED:
            score = 0  # no control makes a prohibited practice compliant

        return {
            "system": system.get("name", "unnamed"),
            "tier": tier.value,
            "compliance_score": score,
            "findings": findings,
        }
