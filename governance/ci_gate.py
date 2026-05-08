"""CI/CD gate thresholds for Chapter 3 risk reports."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple


def evaluate_gate(
    report: Dict,
    *,
    min_score: float = 80.0,
    max_failed_checks: int = 3,
    max_label_chi2: Optional[float] = None,
) -> Tuple[bool, List[str]]:
    """
    Return whether the report passes deployment gate rules.

    Failure when: any critical check failed; composite score below min_score;
    failed check count exceeds max_failed_checks; or when max_label_chi2 is set,
    report[\"label_drift_chi2\"] is present and exceeds that ceiling.
    """
    reasons: List[str] = []
    critical = report.get("critical_failures") or []
    if critical:
        reasons.append(f"critical checks failed: {', '.join(critical)}")
    details = report.get("details") or []
    failed_ct = sum(1 for row in details if not row.get("passed"))
    if failed_ct > max_failed_checks:
        reasons.append(f"too many failed checks ({failed_ct} > {max_failed_checks})")
    score = float(report.get("risk_score", 0.0))
    if score < min_score:
        reasons.append(f"score {score} below minimum {min_score}")

    if max_label_chi2 is not None:
        chi = report.get("label_drift_chi2")
        if chi is not None and float(chi) > float(max_label_chi2):
            reasons.append(
                f"label drift chi-square {float(chi):.4f} exceeds maximum {max_label_chi2}"
            )

    return len(reasons) == 0, reasons
