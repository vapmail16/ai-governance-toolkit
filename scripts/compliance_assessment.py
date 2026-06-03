#!/usr/bin/env python3
"""Run Chapter 4 regulatory compliance assessment and audit report generation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from governance.compliance import (  # noqa: E402
    ComplianceMapper,
    ComplianceMonitor,
    assemble_documentation,
    build_annex_artifacts,
    evidence_dates_from_metadata,
    generate_audit_report,
    render_audit_report_jinja,
    system_context_from_metadata,
)
from governance.registry import GovernanceRegistry  # noqa: E402
from governance.schema import GovernanceMetadata  # noqa: E402


def _load_metadata(args: argparse.Namespace) -> GovernanceMetadata:
    if args.metadata_json:
        raw = json.loads(Path(args.metadata_json).read_text(encoding="utf-8"))
        return GovernanceMetadata(**raw)
    if args.model_id:
        reg = GovernanceRegistry(registry_path=args.registry_path)
        meta = reg.get_model(args.model_id)
        if meta is None:
            raise SystemExit(f"Model '{args.model_id}' not found in {args.registry_path}")
        return meta
    raise SystemExit("Provide --metadata-json or --model-id")


def main() -> int:
    parser = argparse.ArgumentParser(description="Regulatory compliance assessment (Chapter 4)")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--metadata-json", help="GovernanceMetadata JSON file")
    src.add_argument("--model-id", help="Model ID in governance registry")
    parser.add_argument(
        "--registry-path",
        default="data/governance_registry.json",
        help="Registry path when using --model-id",
    )
    parser.add_argument("--output-json", default="compliance_assessment.json")
    parser.add_argument("--output-report", default="compliance_audit_report.md")
    parser.add_argument("--output-documentation", default=None, help="Annex IV manifest JSON")
    parser.add_argument(
        "--use-jinja-template",
        action="store_true",
        help="Render audit report from templates/compliance_audit_report.md.j2",
    )
    parser.add_argument(
        "--monitor",
        action="store_true",
        help="Run continuous compliance monitor (evidence freshness + gap alerts)",
    )
    parser.add_argument("--evidence-max-age-days", type=int, default=180)
    args = parser.parse_args()

    meta = _load_metadata(args)
    system = system_context_from_metadata(meta)
    mapper = ComplianceMapper()
    assessment = mapper.assess(system)

    findings_serializable = [
        {
            "requirement_id": f.requirement_id,
            "reference": f.reference,
            "title": f.title,
            "status": f.status,
            "missing_controls": list(f.missing_controls),
            "missing_evidence": list(f.missing_evidence),
        }
        for f in assessment["findings"]
    ]
    assessment_out = {
        "system": assessment["system"],
        "tier": assessment["tier"],
        "compliance_score": assessment["compliance_score"],
        "findings": findings_serializable,
    }

    artifacts = build_annex_artifacts(meta)
    doc = assemble_documentation(
        {"name": meta.model_id, "tier": assessment["tier"]},
        artifacts,
    )

    if args.use_jinja_template:
        report_md = render_audit_report_jinja(assessment, doc)
    else:
        report_md = generate_audit_report(assessment, doc)

    Path(args.output_json).write_text(json.dumps(assessment_out, indent=2), encoding="utf-8")
    Path(args.output_report).write_text(report_md, encoding="utf-8")
    if args.output_documentation:
        Path(args.output_documentation).write_text(json.dumps(doc, indent=2), encoding="utf-8")

    if args.monitor:
        dates = evidence_dates_from_metadata(meta, system["available_evidence"])
        monitored = ComplianceMonitor(mapper, evidence_max_age_days=args.evidence_max_age_days).check(
            system, dates
        )
        assessment_out["monitoring"] = {
            "healthy": monitored["healthy"],
            "alerts": monitored["alerts"],
        }
        Path(args.output_json).write_text(json.dumps(assessment_out, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "tier": assessment["tier"],
                "compliance_score": assessment["compliance_score"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
