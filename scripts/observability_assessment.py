#!/usr/bin/env python3
"""Chapter 6 observability assessment: drift snapshot, alerts, Prometheus export."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from governance.observability import (  # noqa: E402
    GovernanceMetrics,
    build_metrics_snapshot,
    evaluate_alert_rules,
    format_alert_lines,
    load_alert_rules,
    snapshot_from_csv_column,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="AI observability assessment (Chapter 6)")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--baseline-csv", help="Baseline feature CSV for PSI/KS")
    src.add_argument("--baseline-npy", help="Baseline numpy .npy array path")
    parser.add_argument("--current-csv", default=None)
    parser.add_argument("--current-npy", default=None)
    parser.add_argument("--feature-column", default=None, help="CSV column for drift")
    parser.add_argument("--accuracy", type=float, default=None)
    parser.add_argument("--latencies", default=None, help="Comma-separated latency seconds")
    parser.add_argument(
        "--alert-rules",
        default="config/observability_alerts.yaml",
        help="YAML alert rules path",
    )
    parser.add_argument("--model-id", default="credit-risk-v7")
    parser.add_argument("--risk-tier", default="high")
    parser.add_argument("--output-json", default="observability_assessment.json")
    parser.add_argument("--prometheus-output", default=None, help="Write Prometheus exposition text")
    args = parser.parse_args()

    latencies = None
    if args.latencies:
        latencies = [float(x.strip()) for x in args.latencies.split(",") if x.strip()]

    if args.baseline_csv:
        if not args.current_csv or not args.feature_column:
            raise SystemExit("--baseline-csv requires --current-csv and --feature-column")
        snapshot = snapshot_from_csv_column(
            args.baseline_csv,
            args.current_csv,
            args.feature_column,
            latencies=latencies,
            accuracy=args.accuracy,
        )
    else:
        base = np.load(args.baseline_npy)
        if not args.current_npy:
            raise SystemExit("--baseline-npy requires --current-npy")
        curr = np.load(args.current_npy)
        snapshot = build_metrics_snapshot(base, curr, latencies=latencies, accuracy=args.accuracy)

    rules = load_alert_rules(Path(args.alert_rules))
    fired = evaluate_alert_rules(snapshot, rules)
    result = {
        "model_id": args.model_id,
        "snapshot": snapshot,
        "alerts": fired,
        "alert_lines": format_alert_lines(fired),
    }

    if args.prometheus_output:
        metrics = GovernanceMetrics()
        metrics.record_inference(args.model_id, args.risk_tier, count=1)
        metrics.set_drift_psi(args.model_id, snapshot["drift_psi"])
        if snapshot.get("accuracy") is not None:
            metrics.set_accuracy(args.model_id, snapshot["accuracy"])
        if latencies:
            metrics.observe_latencies(args.model_id, latencies)
        Path(args.prometheus_output).write_bytes(metrics.expose())

    Path(args.output_json).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 1 if any(a["severity"] == "critical" for a in fired) else 0


if __name__ == "__main__":
    raise SystemExit(main())
