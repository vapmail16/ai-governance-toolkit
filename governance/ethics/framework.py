"""Ethical validation framework (Chapter 5)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .criteria import CRITERIA, EthicalCriterion
from .validators import VALIDATORS


class EthicalValidator:
    """Score a decision against ethical criteria and return allow, review, or block."""

    def __init__(
        self,
        criteria: Optional[List[EthicalCriterion]] = None,
        review_threshold: int = 80,
        fairness_tolerance: float = 0.1,
        confidence_floor: float = 0.70,
    ) -> None:
        self.criteria = criteria if criteria is not None else list(CRITERIA)
        self.review_threshold = review_threshold
        self.fairness_tolerance = fairness_tolerance
        self.confidence_floor = confidence_floor

    def evaluate(self, decision: Dict[str, Any]) -> Dict[str, Any]:
        score, failures, blocked = 0, [], False
        for c in self.criteria:
            passed = self._run_validator(c.criterion_id, decision)
            if passed:
                score += c.weight
            else:
                failures.append(c.criterion_id)
                if c.blocking:
                    blocked = True
        if blocked:
            verdict = "block"
        elif score >= self.review_threshold:
            verdict = "allow"
        else:
            verdict = "review"
        return {"score": score, "verdict": verdict, "failures": failures}

    def _run_validator(self, criterion_id: str, decision: Dict[str, Any]) -> bool:
        fn = VALIDATORS[criterion_id]
        if criterion_id == "fairness":
            return fn(decision, tolerance=self.fairness_tolerance)
        if criterion_id == "confidence":
            return fn(decision, floor=self.confidence_floor)
        return fn(decision)
