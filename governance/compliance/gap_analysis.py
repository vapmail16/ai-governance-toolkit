"""Gap analysis between obligations and implemented controls (Chapter 4)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Set

from governance.compliance.requirements import RegulatoryRequirement


@dataclass
class Finding:
    requirement_id: str
    reference: str
    title: str
    status: str  # satisfied | partial | missing
    missing_controls: tuple[str, ...]
    missing_evidence: tuple[str, ...]


def analyze(
    requirements: Iterable[RegulatoryRequirement],
    implemented_controls: Set[str],
    available_evidence: Set[str],
) -> list[Finding]:
    """Compare required controls and evidence against what the system records."""
    findings: list[Finding] = []
    for req in requirements:
        missing_c = tuple(c for c in req.required_controls if c not in implemented_controls)
        missing_e = tuple(e for e in req.evidence_types if e not in available_evidence)
        if not missing_c and not missing_e:
            status = "satisfied"
        elif missing_c == req.required_controls and missing_e == req.evidence_types:
            status = "missing"
        else:
            status = "partial"
        findings.append(
            Finding(
                requirement_id=req.requirement_id,
                reference=req.reference,
                title=req.title,
                status=status,
                missing_controls=missing_c,
                missing_evidence=missing_e,
            )
        )
    return findings
