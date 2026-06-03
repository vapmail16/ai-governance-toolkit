"""
Governance Dashboard

A Streamlit-based dashboard for visualizing AI governance status across
the organization. Provides real-time visibility into model inventory,
risk distribution, approval status, and compliance posture.

Run with: streamlit run dashboards/governance_dash.py
"""

import sys
from pathlib import Path

# Add parent directory to path so we can import governance package
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import pandas as pd
from governance.registry import GovernanceRegistry
from governance.schema import RiskTier, ApprovalStatus
from governance.default_checks import build_default_engine
from governance.compliance import ComplianceMapper, system_context_from_metadata
from governance.ethics import EthicalValidator, oversight_mode


@st.cache_data(show_spinner=False)
def evaluate_models_batch(model_ids: tuple, registry_path_str: str, registry_mtime: float) -> dict:
    """Cached risk evaluations keyed by model_id (mtime busts cache when registry file changes)."""
    del registry_mtime  # fingerprint only
    reg = GovernanceRegistry(registry_path=registry_path_str)
    engine = build_default_engine()
    out = {}
    for mid in model_ids:
        meta = reg.get_model(mid)
        if meta:
            out[mid] = engine.evaluate(meta)
    return out


@st.cache_data(show_spinner=False)
def evaluate_compliance_batch(model_ids: tuple, registry_path_str: str, registry_mtime: float) -> dict:
    """Cached EU AI Act compliance scores keyed by model_id."""
    del registry_mtime
    reg = GovernanceRegistry(registry_path=registry_path_str)
    mapper = ComplianceMapper()
    out = {}
    for mid in model_ids:
        meta = reg.get_model(mid)
        if meta:
            out[mid] = mapper.assess(system_context_from_metadata(meta))
    return out


def main():
    """Main dashboard application."""

    # Page configuration
    st.set_page_config(
        page_title="AI Governance Dashboard",
        page_icon="🛡️",
        layout="wide"
    )

    # Title and description
    st.title("🛡️ AI Governance Dashboard")
    st.markdown("""
    Real-time visibility into AI model governance across your organization.
    Monitor compliance status, track approvals, and identify governance gaps.
    """)

    # Initialize registry
    registry = GovernanceRegistry()

    # Get statistics
    stats = registry.get_stats()
    models = registry.list_models()

    # Display key metrics in columns
    st.header("Key Metrics")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="Total Models",
            value=stats["total_models"]
        )

    with col2:
        st.metric(
            label="Pending Reviews",
            value=stats["pending_reviews"],
            delta=None,
            delta_color="inverse"
        )

    with col3:
        st.metric(
            label="High/Critical Risk",
            value=stats["high_risk_count"],
            delta=None,
            delta_color="inverse"
        )

    with col4:
        approved_count = stats["approval_distribution"].get("approved", 0)
        approval_rate = (approved_count / stats["total_models"] * 100) if stats["total_models"] > 0 else 0
        st.metric(
            label="Approval Rate",
            value=f"{approval_rate:.1f}%"
        )

    # Risk Distribution Chart
    st.header("Risk Distribution")
    if stats["risk_distribution"]:
        risk_df = pd.DataFrame([
            {"Risk Tier": tier.upper(), "Count": count}
            for tier, count in stats["risk_distribution"].items()
        ])
        st.bar_chart(risk_df.set_index("Risk Tier"))
    else:
        st.info("No models registered yet.")

    # Approval Status Distribution
    st.header("Approval Status Distribution")
    if stats["approval_distribution"]:
        col1, col2 = st.columns(2)

        with col1:
            approval_df = pd.DataFrame([
                {"Status": status.replace("_", " ").title(), "Count": count}
                for status, count in stats["approval_distribution"].items()
            ])
            st.bar_chart(approval_df.set_index("Status"))

        with col2:
            # Business unit distribution
            st.subheader("Models by Business Unit")
            bu_df = pd.DataFrame([
                {"Business Unit": bu, "Count": count}
                for bu, count in stats["business_unit_distribution"].items()
            ])
            st.dataframe(bu_df, use_container_width=True)

    # Filters
    st.header("Model Registry")

    col1, col2, col3 = st.columns(3)

    with col1:
        business_units = ["All"] + sorted(list(set(m.business_unit for m in models)))
        selected_bu = st.selectbox("Filter by Business Unit", business_units)

    with col2:
        risk_tiers = ["All"] + [tier.value for tier in RiskTier]
        selected_risk = st.selectbox("Filter by Risk Tier", risk_tiers)

    with col3:
        approval_statuses = ["All"] + [status.value for status in ApprovalStatus]
        selected_status = st.selectbox("Filter by Approval Status", approval_statuses)

    # Apply filters
    filtered_models = registry.list_models(
        business_unit=None if selected_bu == "All" else selected_bu,
        risk_tier=None if selected_risk == "All" else selected_risk,
        approval_status=None if selected_status == "All" else selected_status
    )

    registry_mtime = registry.registry_path.stat().st_mtime
    risk_by_id = evaluate_models_batch(
        tuple(m.model_id for m in filtered_models),
        str(registry.registry_path),
        registry_mtime,
    )
    compliance_by_id = evaluate_compliance_batch(
        tuple(m.model_id for m in filtered_models),
        str(registry.registry_path),
        registry_mtime,
    )

    # Display models table
    if filtered_models:
        models_data = []
        for model in filtered_models:
            ev = risk_by_id.get(model.model_id, {})
            comp = compliance_by_id.get(model.model_id, {})
            crit = ev.get("critical_failures") or []
            if crit or ev.get("passed") is False:
                gate_sig = "🔴"
            elif ev.get("passed") is True:
                gate_sig = "🟢"
            else:
                gate_sig = "—"
            models_data.append({
                "Model ID": model.model_id,
                "Model Name": model.model_name,
                "Owner": model.owner,
                "Business Unit": model.business_unit,
                "Risk Tier": model.risk_tier.upper(),
                "Status": model.approval_status.replace("_", " ").title(),
                "Last Reviewed": model.last_reviewed.strftime("%Y-%m-%d") if model.last_reviewed else "Never",
                "Compliance Tags": ", ".join(model.compliance_tags) if model.compliance_tags else "None",
                "Risk score": ev.get("risk_score", ""),
                "Gate": gate_sig,
                "EU AI Act tier": comp.get("tier", ""),
                "Compliance %": comp.get("compliance_score", ""),
            })

        df = pd.DataFrame(models_data)

        # Color code risk tiers
        def highlight_risk(row):
            if row["Risk Tier"] == "CRITICAL":
                return ['background-color: #ffcccc'] * len(row)
            elif row["Risk Tier"] == "HIGH":
                return ['background-color: #ffe6cc'] * len(row)
            return [''] * len(row)

        styled_df = df.style.apply(highlight_risk, axis=1)
        st.dataframe(styled_df, use_container_width=True)

        # Model details expander
        st.subheader("Model Details")
        selected_model_id = st.selectbox(
            "Select a model to view details",
            options=[m.model_id for m in filtered_models],
            format_func=lambda x: f"{x} - {next(m.model_name for m in filtered_models if m.model_id == x)}"
        )

        if selected_model_id:
            selected_model = registry.get_model(selected_model_id)
            if selected_model:
                col1, col2 = st.columns(2)

                with col1:
                    st.write("**Description:**")
                    st.write(selected_model.description or "No description provided")

                    st.write("**Compliance Tags:**")
                    if selected_model.compliance_tags:
                        for tag in selected_model.compliance_tags:
                            st.badge(tag, icon="✓")
                    else:
                        st.write("No compliance tags")

                with col2:
                    st.write("**Audit Trail:**")
                    if selected_model.audit_trail:
                        for entry in selected_model.audit_trail[-5:]:  # Show last 5 entries
                            st.text(entry)
                        if len(selected_model.audit_trail) > 5:
                            st.caption(f"... and {len(selected_model.audit_trail) - 5} more entries")
                    else:
                        st.write("No audit trail entries")

                    st.divider()
                    st.write("**Chapter 4 — Regulatory compliance (EU AI Act mapping)**")
                    comp_eval = compliance_by_id.get(selected_model_id, {})
                    if comp_eval:
                        cc1, cc2 = st.columns(2)
                        with cc1:
                            st.metric("EU AI Act tier", comp_eval.get("tier", "—"))
                        with cc2:
                            st.metric("Compliance score", f"{comp_eval.get('compliance_score', '—')}%")
                        pending = [
                            f.reference
                            for f in comp_eval.get("findings", [])
                            if getattr(f, "status", None) != "satisfied"
                        ]
                        if pending:
                            st.warning("Open obligations: " + ", ".join(pending[:8]))

                    st.divider()
                    st.write("**Chapter 3 — Risk scoring (default checks)**")
                    risk_eval = build_default_engine().evaluate(selected_model)
                    rc1, rc2, rc3 = st.columns(3)
                    with rc1:
                        st.metric("Composite risk score", risk_eval["risk_score"])
                    with rc2:
                        st.metric("All checks passed", "Yes" if risk_eval["passed"] else "No")
                    with rc3:
                        crit = risk_eval.get("critical_failures") or []
                        st.metric("Critical failures", len(crit))
                    if crit:
                        st.error("Critical failed checks: " + ", ".join(crit))
                    failed_names = [
                        d["name"] for d in risk_eval.get("details", []) if not d.get("passed")
                    ]
                    if failed_names:
                        st.warning("Failed checks: " + ", ".join(failed_names[:12]))

                    st.divider()
                    st.write("**Chapter 5 — Ethical validation (sample credit decision)**")
                    sample_decision = {
                        "domain": "credit_scoring",
                        "factors_used": ["income"],
                        "fairness_gap": 0.22,
                        "confidence": 0.61,
                    }
                    ethical = EthicalValidator().evaluate(sample_decision)
                    ec1, ec2, ec3 = st.columns(3)
                    with ec1:
                        st.metric("Ethical score", ethical["score"])
                    with ec2:
                        st.metric("Verdict", ethical["verdict"])
                    with ec3:
                        tier_label = comp_eval.get("tier") if comp_eval else str(selected_model.risk_tier.value)
                        st.metric(
                            "Oversight mode",
                            oversight_mode(str(tier_label).lower(), ethical["verdict"]).value,
                        )
                    if ethical.get("failures"):
                        st.warning("Failed criteria: " + ", ".join(ethical["failures"]))

    else:
        st.info("No models match the selected filters.")

    # Footer
    st.markdown("---")
    st.caption("AI Governance Toolkit — Chapters 1–5 (registry, fairness, risk, compliance, ethics)")


if __name__ == "__main__":
    main()
