#!/usr/bin/env python3
"""
Offline monitoring reassessment (Chapter 3): CSV drift + optional Evidently-style JSON → risk report.

No cloud integrations. Intended for scheduled batch jobs or local demos.
"""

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
from governance.gate_policy import load_gate_policy, resolve_gate_limits  # noqa: E402
from governance.monitoring.reassessment import offline_reassessment_report  # noqa: E402
from governance.risk_reporting import render_html_report, render_markdown_report  # noqa: E402
from governance.schema import GovernanceMetadata  # noqa: E402


def _load_metadata(args: argparse.Namespace):
    if args.metadata_json:
        raw = json.loads(Path(args.metadata_json).read_text(encoding="utf-8"))
        return GovernanceMetadata(**raw)
    if args.model_config:
        cfg = json.loads(Path(args.model_config).read_text(encoding="utf-8"))
        platform = args.platform or cfg.get("platform")
        return resolve_metadata(cfg, platform_override=platform)
    raise SystemExit("Provide --metadata-json or --model-config")


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline drift + governance reassessment")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--metadata-json", help="Path to GovernanceMetadata JSON document")
    src.add_argument("--model-config", help="Path to risk-assessment style platform config JSON")
    parser.add_argument("--platform", default=None, help="Override platform when using model-config")
    parser.add_argument("--baseline-features", default=None, help="Baseline feature CSV path")
    parser.add_argument("--current-features", default=None, help="Current feature CSV path")
    parser.add_argument("--feature-column", default=None, help="Numeric column name for input PSI")
    parser.add_argument("--baseline-predictions", default=None, help="Baseline predictions CSV path")
    parser.add_argument("--current-predictions", default=None, help="Current predictions CSV path")
    parser.add_argument("--prediction-column", default=None, help="Column for categorical predictions")
    parser.add_argument("--evidently-json", default=None, help="Evidently-like drift metrics JSON path")
    parser.add_argument(
        "--label-counts-json",
        default=None,
        help="JSON with baseline/current label histograms for chi-square drift",
    )
    parser.add_argument("--psi-bins", type=int, default=10)
    parser.add_argument("--output-report", default="monitoring_risk_report.json")
    parser.add_argument("--output-metadata", default=None, help="Write metadata snapshot after drift merge")
    parser.add_argument("--markdown-output", default=None, help="Optional Markdown summary path")
    parser.add_argument("--html-output", default=None, help="Optional HTML report path")
    parser.add_argument("--enforce-gate", action="store_true", help="Fail if deployment gate thresholds fail")
    parser.add_argument(
        "--gate-policy",
        default=None,
        help="YAML gate policy path (tier limits). Used with --enforce-gate when set.",
    )
    parser.add_argument("--min-score", type=float, default=80.0)
    parser.add_argument("--max-failed-checks", type=int, default=3)
    args = parser.parse_args()

    features_ok = args.baseline_features and args.current_features and args.feature_column
    preds_ok = args.baseline_predictions and args.current_predictions and args.prediction_column
    if args.baseline_features or args.current_features or args.feature_column:
        if not features_ok:
            raise SystemExit(
                "Feature drift requires --baseline-features, --current-features, and --feature-column together."
            )
    if args.baseline_predictions or args.current_predictions or args.prediction_column:
        if not preds_ok:
            raise SystemExit(
                "Prediction drift requires --baseline-predictions, "
                "--current-predictions, and --prediction-column together."
            )

    meta = _load_metadata(args)
    updated, report = offline_reassessment_report(
        meta,
        baseline_features_csv=args.baseline_features,
        current_features_csv=args.current_features,
        feature_column_for_psi=args.feature_column,
        baseline_predictions_csv=args.baseline_predictions,
        current_predictions_csv=args.current_predictions,
        prediction_column=args.prediction_column,
        evidently_export_json=args.evidently_json,
        label_counts_json=args.label_counts_json,
        psi_bins=args.psi_bins,
    )

    report["model_id"] = updated.model_id
    report["model_name"] = updated.model_name
    report["current_input_psi"] = updated.current_input_psi
    report["current_output_psi"] = updated.current_output_psi
    report["markdown_report"] = render_markdown_report(report)
    if args.html_output:
        Path(args.html_output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.html_output).write_text(render_html_report(report), encoding="utf-8")

    out_rep = Path(args.output_report)
    out_rep.parent.mkdir(parents=True, exist_ok=True)
    out_rep.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if args.output_metadata:
        Path(args.output_metadata).write_text(updated.model_dump_json(indent=2), encoding="utf-8")

    md_target = args.markdown_output
    if md_target:
        Path(md_target).write_text(report["markdown_report"], encoding="utf-8")

    print(json.dumps({"risk_score": report["risk_score"], "passed": report["passed"]}, indent=2))

    if args.enforce_gate:
        gate_path = args.gate_policy or os.environ.get("GOVERNANCE_GATE_POLICY")
        if gate_path:
            policy = load_gate_policy(gate_path)
            limits = resolve_gate_limits(policy, updated)
            ok, reasons = evaluate_gate(
                report,
                min_score=limits.min_score,
                max_failed_checks=limits.max_failed_checks,
                max_label_chi2=limits.max_label_chi2,
            )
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
