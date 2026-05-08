"""
Risk scoring engine (Chapter 3).

Rules-based, pluggable weighted checks produce an auditable composite score.
"""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List


@dataclass
class RiskCheck:
    """Single governance check definition."""

    name: str
    description: str
    check_fn: Callable[[Any], bool]
    weight: float = 1.0
    category: str = "general"
    severity: str = "medium"


@dataclass
class CheckResult:
    """Outcome of running one check."""

    name: str
    category: str
    weight: float
    passed: bool
    severity: str
    message: str = ""


@dataclass
class RiskScoringEngine:
    """Runs registered checks against governance metadata."""

    checks: List[RiskCheck] = field(default_factory=list)

    def register_check(self, check: RiskCheck) -> None:
        self.checks.append(check)

    def clear_checks(self) -> None:
        self.checks.clear()

    def evaluate(self, metadata: Any) -> Dict[str, Any]:
        results: List[CheckResult] = []
        for check in self.checks:
            try:
                passed = bool(check.check_fn(metadata))
                msg = "" if passed else f"Check failed: {check.description}"
            except Exception as exc:  # noqa: BLE001 — intentional isolation per check
                passed = False
                msg = f"Check raised exception: {type(exc).__name__}: {exc}"
            results.append(
                CheckResult(
                    name=check.name,
                    category=check.category,
                    weight=check.weight,
                    passed=passed,
                    severity=check.severity,
                    message=msg,
                )
            )
        total_weight = sum(r.weight for r in results) or 1.0
        passed_weight = sum(r.weight for r in results if r.passed)
        score = round(passed_weight / total_weight * 100, 1)
        critical_failures = [r.name for r in results if not r.passed and r.severity == "critical"]
        return {
            "risk_score": score,
            "passed": all(r.passed for r in results) if results else True,
            "critical_failures": critical_failures,
            "details": [r.__dict__ for r in results],
        }
