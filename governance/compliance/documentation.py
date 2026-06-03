"""Annex IV technical documentation assembler (Chapter 4)."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, Mapping

ANNEX_IV_SECTIONS = [
    ("general_description", "General description of the AI system"),
    ("development_process", "Development process and design choices"),
    ("data_governance", "Data and data governance"),
    ("performance_metrics", "Performance, accuracy, and robustness"),
    ("risk_management", "Risk management measures"),
    ("human_oversight", "Human oversight measures"),
    ("changes_log", "Record of changes over the lifecycle"),
]


def assemble_documentation(
    system: Mapping[str, Any],
    artifacts: Mapping[str, str],
) -> Dict[str, Any]:
    """Build an Annex IV-structured technical documentation record."""
    sections = []
    for key, heading in ANNEX_IV_SECTIONS:
        sections.append(
            {
                "section": heading,
                "artifact": artifacts.get(key),
                "present": key in artifacts,
            }
        )
    return {
        "system": system.get("name") or system.get("system", "unnamed"),
        "tier": system.get("tier"),
        "compiled_on": date.today().isoformat(),
        "sections": sections,
    }
