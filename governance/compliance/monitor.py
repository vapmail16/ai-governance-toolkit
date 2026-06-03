"""Continuous compliance monitoring (Chapter 4)."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, Mapping, Optional

from governance.compliance.mapper import ComplianceMapper


class ComplianceMonitor:
    """Re-assess a system on a schedule and flag posture degradation."""

    def __init__(
        self,
        mapper: Optional[ComplianceMapper] = None,
        evidence_max_age_days: int = 180,
    ):
        self.mapper = mapper or ComplianceMapper()
        self.evidence_max_age_days = evidence_max_age_days

    def check(
        self,
        system: Mapping[str, Any],
        evidence_dates: Mapping[str, date],
        today: Optional[date] = None,
    ) -> Dict[str, Any]:
        today = today or date.today()
        result = self.mapper.assess(system)
        alerts: list[str] = []
        cutoff = today - timedelta(days=self.evidence_max_age_days)

        for item, produced in evidence_dates.items():
            if produced < cutoff:
                alerts.append(
                    f"evidence '{item}' is older than {self.evidence_max_age_days} days"
                )

        for finding in result["findings"]:
            if finding.status != "satisfied":
                alerts.append(f"{finding.reference} is {finding.status}")

        result["alerts"] = alerts
        result["healthy"] = not alerts
        return result
