"""Map HITL activity onto Chapter 4 compliance control identifiers."""

from __future__ import annotations

from typing import Set

from governance.ethics.review import ReviewRecord
from governance.schema import GovernanceMetadata


def controls_from_reviews(records: list[ReviewRecord]) -> Set[str]:
    """Derive implemented control IDs from completed human reviews."""
    if not records:
        return set()
    controls: Set[str] = {"human_review"}
    if any(r.action in ("override", "reject") for r in records):
        controls.add("override_mechanism")
    return controls


def evidence_from_reviews(records: list[ReviewRecord]) -> Set[str]:
    """Derive evidence artifact IDs from completed human reviews."""
    if not records:
        return set()
    evidence = {"oversight_procedure", "review_log"}
    if any(r.action in ("override", "reject", "approve") for r in records):
        evidence.add("override_log")
    return evidence


def apply_hitl_to_metadata(meta: GovernanceMetadata, records: list[ReviewRecord]) -> GovernanceMetadata:
    """Merge HITL evidence into metadata for compliance reassessment."""
    controls = set(meta.implemented_controls or [])
    evidence = set(meta.available_evidence or [])
    controls |= controls_from_reviews(records)
    evidence |= evidence_from_reviews(records)
    return meta.model_copy(
        update={
            "human_oversight_required": True,
            "implemented_controls": sorted(controls),
            "available_evidence": sorted(evidence),
        }
    )
