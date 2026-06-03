"""Transparency payloads for human reviewers (Chapter 5)."""

from __future__ import annotations

from typing import Any, Dict, List


def build_review_packet(
    request: Dict[str, Any],
    evaluation: Dict[str, Any],
    *,
    factors_label: str = "factors_used",
) -> Dict[str, Any]:
    """Assemble information a reviewer needs before approving or overriding."""
    factors: List[str] = list(request.get(factors_label, []))
    return {
        "factors_used": factors,
        "fairness_gap": request.get("fairness_gap"),
        "confidence": request.get("confidence"),
        "domain": request.get("domain", "default"),
        "score": evaluation.get("score"),
        "verdict": evaluation.get("verdict"),
        "failures": evaluation.get("failures", []),
        "explanation_stub": (
            f"Decision uses {factors}; failed criteria: {evaluation.get('failures', [])}"
        ),
    }
