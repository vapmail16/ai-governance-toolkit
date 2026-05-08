"""Human-readable risk assessment reports (Chapter 3)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from jinja2 import Environment, FileSystemLoader, select_autoescape


def render_markdown_report(payload: Dict[str, Any]) -> str:
    """
    Render evaluation payload (engine output plus optional model context) as Markdown.
    """
    score = payload.get("risk_score")
    passed = payload.get("passed")
    critical = payload.get("critical_failures", [])
    details: List[Dict[str, Any]] = payload.get("details", [])
    model_id = payload.get("model_id", "")
    model_name = payload.get("model_name", "")

    lines = [
        "# AI governance risk assessment",
        "",
        f"- **Model ID**: `{model_id}`" if model_id else "- **Model ID**: *(not set)*",
        f"- **Model name**: {model_name}" if model_name else "",
        f"- **Composite risk score**: {score}",
        f"- **All checks passed**: {passed}",
        f"- **Critical failures**: {', '.join(critical) if critical else 'none'}",
        "",
        "## Check details",
        "",
        "| Check | Category | Weight | Passed | Severity | Notes |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in details:
        msg = str(row.get("message", "")).replace("|", "\\|").replace("\n", " ")
        lines.append(
            "| {name} | {category} | {weight} | {passed} | {severity} | {msg} |".format(
                name=row.get("name", ""),
                category=row.get("category", ""),
                weight=row.get("weight", ""),
                passed=row.get("passed", ""),
                severity=row.get("severity", ""),
                msg=msg[:500],
            )
        )
    lines.append("")
    return "\n".join(line for line in lines if line is not None)


def _template_env() -> Environment:
    tpl_dir = Path(__file__).resolve().parent / "templates"
    return Environment(
        loader=FileSystemLoader(str(tpl_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )


def render_html_report(payload: Dict[str, Any]) -> str:
    """Single-page HTML suitable for browser print-to-PDF."""
    env = _template_env()
    template = env.get_template("risk_report.html.j2")
    return template.render(report=payload)
