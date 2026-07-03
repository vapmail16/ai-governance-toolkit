"""Governance alert rule evaluation (Chapter 6)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Mapping, MutableMapping, Optional

import yaml


def load_alert_rules(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load alert rules YAML; returns built-in defaults when file is missing."""
    defaults = [
        {
            "name": "drift_psi_high",
            "metric": "drift_psi",
            "op": "gt",
            "threshold": 0.25,
            "severity": "critical",
            "owner": "risk-analytics",
        },
        {
            "name": "accuracy_floor",
            "metric": "accuracy",
            "op": "lt",
            "threshold": 0.80,
            "severity": "critical",
            "owner": "model-owner",
        },
        {
            "name": "latency_ceiling",
            "metric": "p95_latency",
            "op": "gt",
            "threshold": 0.30,
            "severity": "warning",
            "owner": "platform-sre",
        },
    ]
    if path is None:
        path = Path("config/observability_alerts.yaml")
    if not path.is_file():
        return defaults
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return list(raw.get("rules", defaults))


def evaluate_alert_rules(
    snapshot: Mapping[str, Any],
    rules: List[Mapping[str, Any]],
) -> List[Dict[str, Any]]:
    """Return rules breached by a metrics snapshot, with owner routing."""
    fired: List[Dict[str, Any]] = []
    for rule in rules:
        value = snapshot.get(rule["metric"])
        if value is None:
            continue
        op = rule.get("op", "gt")
        threshold = float(rule["threshold"])
        breached = (float(value) > threshold) if op == "gt" else (float(value) < threshold)
        if breached:
            fired.append(
                {
                    "rule": rule["name"],
                    "severity": rule["severity"],
                    "value": round(float(value), 4),
                    "threshold": threshold,
                    "owner": rule["owner"],
                    "metric": rule["metric"],
                }
            )
    return fired


def format_alert_lines(fired: List[Mapping[str, Any]]) -> List[str]:
    """Human-readable alert lines matching the chapter example."""
    lines = []
    for alert in fired:
        sev = str(alert["severity"]).upper()
        lines.append(
            f"[{sev}] {alert['rule']}  value={alert['value']}  "
            f"threshold={alert['threshold']}  -> {alert['owner']}"
        )
    return lines
