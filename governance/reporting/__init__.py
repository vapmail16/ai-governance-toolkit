"""Narrative risk reports for governance committees (Chapter 3)."""

from datetime import datetime, timezone
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

DEFAULT_TEMPLATE_DIR = str(Path(__file__).resolve().parent / "templates")


class RiskReportGenerator:
    def __init__(self, template_dir: str = DEFAULT_TEMPLATE_DIR):
        self.env = Environment(loader=FileSystemLoader(template_dir))

    def generate_markdown(self, model_metadata, engine_result) -> str:
        template = self.env.get_template("risk_report.md.j2")
        return template.render(
            generated_at=datetime.now(timezone.utc).isoformat(),
            model=model_metadata,
            result=engine_result,
            passed=engine_result["passed"],
            score=engine_result["risk_score"],
            critical_failures=engine_result.get("critical_failures", []),
            failed_checks=[d for d in engine_result["details"]
                           if not d["passed"]],
            passed_checks=[d for d in engine_result["details"]
                           if d["passed"]],
        )


__all__ = ["RiskReportGenerator"]
