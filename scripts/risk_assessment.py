#!/usr/bin/env python3
"""Run Chapter 3 risk scoring from CI/CD or locally."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from governance.adapters.resolver import resolve_metadata  # noqa: E402
from governance.ci_gate import evaluate_gate  # noqa: E402
from governance.default_checks import build_default_engine  # noqa: E402
from governance.gate_policy import gate_decision, load_gate_policy, resolve_gate_limits  # noqa: E402
from governance.risk_reporting import render_html_report, render_markdown_report  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="AI governance risk assessment (Chapter 3)")
    parser.add_argument(
        "--model-config",
        default="models/config.json",
        help="Path to JSON configuration consumed by platform adapters",
    )
    parser.add_argument(
        "--platform",
        default=None,
        help="Override platform key inside config (defaults to config or GOVERNANCE_PLATFORM)",
    )
    parser.add_argument(
        "--output",
        default="risk_report.json",
        help="Path for structured JSON report output",
    )
    parser.add_argument(
        "--markdown-output",
        default=None,
        help="Optional path for Markdown report (defaults to <output>.md if --enforce-gate)",
    )
    parser.add_argument(
        "--enforce-gate",
        action="store_true",
        help="Exit non-zero when gate thresholds fail (score, critical failures, failed count)",
    )
    parser.add_argument(
        "--min-score",
        type=float,
        default=80.0,
        help="Minimum composite score when --enforce-gate is set",
    )
    parser.add_argument(
        "--max-failed-checks",
        type=int,
        default=3,
        help="Maximum failing checks allowed when --enforce-gate is set",
    )
    parser.add_argument(
        "--gate-policy",
        default=None,
        help="YAML gate policy (tier thresholds). When set with --enforce-gate, overrides "
        "--min-score / --max-failed-checks.",
    )
    parser.add_argument(
        "--html-output",
        default=None,
        help="Optional path for HTML report (print-friendly / PDF)",
    )
    args = parser.parse_args()

    cfg_path = Path(args.model_config)
    config = json.loads(cfg_path.read_text(encoding="utf-8"))
    platform = args.platform or os.environ.get("GOVERNANCE_PLATFORM") or config.get("platform")

    metadata = resolve_metadata(config, platform_override=platform)
    engine = build_default_engine()
    report = engine.evaluate(metadata)
    report["model_id"] = metadata.model_id
    report["model_name"] = metadata.model_name
    tier = metadata.risk_tier
    report["risk_tier"] = tier.value if hasattr(tier, "value") else str(tier)
    report["markdown_report"] = render_markdown_report(report)
    if args.html_output:
        Path(args.html_output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.html_output).write_text(render_html_report(report), encoding="utf-8")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    md_target = args.markdown_output
    if md_target is None and args.enforce_gate:
        md_target = str(out_path.with_suffix(".md"))
    if md_target:
        Path(md_target).write_text(report["markdown_report"], encoding="utf-8")

    print(json.dumps({"risk_score": report["risk_score"], "passed": report["passed"]}, indent=2))

    if args.enforce_gate:
        if args.gate_policy:
            policy = load_gate_policy(args.gate_policy)
            limits = resolve_gate_limits(policy, metadata)
            ok, reasons = evaluate_gate(
                report,
                min_score=limits.min_score,
                max_failed_checks=limits.max_failed_checks,
                max_label_chi2=limits.max_label_chi2,
            )
            decision = gate_decision(report, report["risk_tier"], policy)
            print(f"Governance gate decision: {decision}")
            if decision != "PASS":
                ok = False
                reasons.append(f"tier policy decision is {decision}")
        else:
            ok, reasons = evaluate_gate(
                report,
                min_score=args.min_score,
                max_failed_checks=args.max_failed_checks,
            )
        if not ok:
            for reason in reasons:
                print(f"GOVERNANCE GATE FAILED: {reason}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
