"""
Chapter 6 governance monitoring dashboard (Streamlit).

Run from repository root:
    streamlit run dashboards/monitoring_dash.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from governance.observability import (  # noqa: E402
    build_metrics_snapshot,
    evaluate_alert_rules,
    format_alert_lines,
    load_alert_rules,
)
from governance.registry import GovernanceRegistry  # noqa: E402


def _load_drift_series() -> tuple[np.ndarray, np.ndarray]:
    base_path = _REPO_ROOT / "data" / "ch03_baseline_features.csv"
    curr_path = _REPO_ROOT / "data" / "ch03_current_features.csv"
    if base_path.is_file() and curr_path.is_file():
        base = pd.read_csv(base_path)["score"].dropna().to_numpy()
        curr = pd.read_csv(curr_path)["score"].dropna().to_numpy()
        return base, curr
    rng = np.random.default_rng(1)
    base = rng.normal(0, 1, size=1500)
    curr = rng.normal(0.8, 1, size=1500)
    return base, curr


def main() -> None:
    st.set_page_config(page_title="AI Governance Monitor", layout="wide")
    st.title("AI Governance Monitor")
    st.caption("Chapter 6 — observability snapshot, drift PSI/KS, governance alerts")

    registry = GovernanceRegistry(registry_path=str(_REPO_ROOT / "data" / "governance_registry.json"))
    models = registry.list_models()
    model_ids = [m.model_id for m in models] or ["credit-risk-v7"]
    model_id = st.selectbox("Model", model_ids)
    window = st.slider("Window (hours)", 1, 168, 24)

    baseline, production = _load_drift_series()
    latencies = [0.08, 0.11, 0.31, 0.09, 0.12]
    accuracy = st.number_input("Rolling accuracy (demo)", min_value=0.0, max_value=1.0, value=0.78, step=0.01)
    accuracy_as_of = st.date_input("Accuracy last reconciled on").isoformat()
    snapshot = build_metrics_snapshot(
        baseline,
        production,
        latencies=latencies,
        accuracy=accuracy,
        accuracy_as_of=accuracy_as_of,
    )
    rules = load_alert_rules(_REPO_ROOT / "config" / "observability_alerts.yaml")
    fired = evaluate_alert_rules(snapshot, rules)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric(
            f"Accuracy, last reconciled {snapshot['accuracy_as_of'] or 'n/a'}",
            f"{snapshot['accuracy']:.3f}" if snapshot["accuracy"] is not None else "n/a",
        )
    with c2:
        st.metric("p95 latency (s)", f"{snapshot['p95_latency']:.3f}")
    with c3:
        st.metric("Drift (PSI)", f"{snapshot['psi']:.3f}", delta=snapshot.get("psi_delta"))
    with c4:
        st.metric("KS verdict", snapshot["ks_verdict"])

    st.write(f"**Window:** {window}h · **PSI verdict:** {snapshot['psi_verdict']}")
    st.bar_chart(snapshot["bucket_contributions"])

    st.subheader("Governance alerts")
    if fired:
        for line in format_alert_lines(fired):
            if "CRITICAL" in line:
                st.error(line)
            else:
                st.warning(line)
    else:
        st.success("No alert rules fired for the current snapshot.")

    selected = next((m for m in models if m.model_id == model_id), None)
    if selected:
        st.subheader("Model context")
        st.write(f"Owner: {selected.owner} · Risk tier: {selected.risk_tier.value}")


if __name__ == "__main__":
    main()
