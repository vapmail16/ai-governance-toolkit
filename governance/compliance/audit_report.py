"""Compliance audit report generation (Chapter 4)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Mapping

from jinja2 import Environment, FileSystemLoader, select_autoescape

from governance.compliance.gap_analysis import Finding


def _finding_rows(findings) -> list[Dict[str, Any]]:
    rows = []
    for f in findings:
        if isinstance(f, Finding):
            rows.append(
                {
                    "reference": f.reference,
                    "title": f.title,
                    "status": f.status.upper(),
                    "missing_controls": list(f.missing_controls),
                    "missing_evidence": list(f.missing_evidence),
                }
            )
        else:
            rows.append(
                {
                    "reference": f["reference"],
                    "title": f["title"],
                    "status": str(f["status"]).upper(),
                    "missing_controls": list(f.get("missing_controls") or []),
                    "missing_evidence": list(f.get("missing_evidence") or []),
                }
            )
    return rows


def generate_audit_report(assessment: Mapping[str, Any], documentation: Mapping[str, Any]) -> str:
    """Render a compliance assessment and documentation status as Markdown."""
    lines = [
        f"# Compliance audit report: {assessment['system']}",
        "",
        f"- Risk tier: {assessment['tier']}",
        f"- Compliance score: {assessment['compliance_score']}%",
        f"- Documentation compiled: {documentation.get('compiled_on', 'n/a')}",
        "",
        "## Findings",
    ]
    for row in _finding_rows(assessment.get("findings") or []):
        lines.append(f"- {row['reference']} ({row['title']}): {row['status']}")
        if row["missing_controls"]:
            lines.append(f"  - Missing controls: {', '.join(row['missing_controls'])}")
        if row["missing_evidence"]:
            lines.append(f"  - Missing evidence: {', '.join(row['missing_evidence'])}")

    lines.extend(["", "## Remediation actions"])
    pending = [
        r
        for r in _finding_rows(assessment.get("findings") or [])
        if r["status"] != "SATISFIED"
    ]
    if not pending:
        lines.append("- None. All applicable obligations are satisfied.")
    else:
        for row in pending:
            items = row["missing_controls"] + row["missing_evidence"]
            lines.append(f"- {row['reference']}: implement and evidence {', '.join(items)}")
    return "\n".join(lines)


def render_audit_report_jinja(assessment: Mapping[str, Any], documentation: Mapping[str, Any]) -> str:
    """Render audit report from Jinja template (templates/compliance_audit_report.md.j2)."""
    tpl_dir = Path(__file__).resolve().parents[2] / "templates"
    if not tpl_dir.exists():
        return generate_audit_report(assessment, documentation)
    env = Environment(
        loader=FileSystemLoader(str(tpl_dir)),
        autoescape=False,
    )
    template = env.get_template("compliance_audit_report.md.j2")
    findings = _finding_rows(assessment.get("findings") or [])
    pending = [f for f in findings if f["status"] != "SATISFIED"]
    return template.render(
        assessment=assessment,
        documentation=documentation,
        findings=findings,
        pending=pending,
    )
