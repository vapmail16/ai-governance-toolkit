"""Oversight effectiveness metrics (Chapter 5)."""

from __future__ import annotations

from typing import Any, Dict, List, Sequence


def oversight_metrics(records: Sequence[Any], total_decisions: int) -> Dict[str, float]:
    """Summarize oversight activity to expose rubber-stamping and load."""
    reviewed = len(records)
    overrides = sum(1 for r in records if getattr(r, "action", None) in ("override", "reject"))
    approvals = sum(1 for r in records if getattr(r, "action", None) == "approve")
    total = max(total_decisions, 1)
    return {
        "automation_rate": round(100 * (total_decisions - reviewed) / total, 2),
        "review_rate": round(100 * reviewed / total, 2),
        "override_rate": round(100 * overrides / reviewed, 2) if reviewed else 0.0,
        "approval_rate": round(100 * approvals / reviewed, 2) if reviewed else 0.0,
    }
