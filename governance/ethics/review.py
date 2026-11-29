"""Human review records and reviewer routing (Chapter 5)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict


@dataclass(frozen=True)
class ReviewRecord:
    request_id: str
    score: int
    verdict: str
    reviewer: str
    action: str
    rationale: str
    decided_at: str


def assign_reviewer(request: Dict[str, Any], roster: Dict[str, str]) -> str:
    """Route a flagged decision to a reviewer by the decision's domain."""
    domain = request.get("domain", "default")
    return roster.get(domain, roster.get("default", "governance@bank.com"))


def record_review(
    request_id: str,
    score: int,
    verdict: str,
    reviewer: str,
    action: str,
    rationale: str,
) -> ReviewRecord:
    """Create an immutable audit record for one human review."""
    return ReviewRecord(
        request_id=request_id,
        score=score,
        verdict=verdict,
        reviewer=reviewer,
        action=action,
        rationale=rationale,
        decided_at=datetime.now(timezone.utc).isoformat(),
    )
