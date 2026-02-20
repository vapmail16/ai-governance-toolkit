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

    # Display models table
    if filtered_models:
        models_data = []
        for model in filtered_models:
            models_data.append({
                "Model ID": model.model_id,
                "Model Name": model.model_name,
                "Owner": model.owner,
                "Business Unit": model.business_unit,
                "Risk Tier": model.risk_tier.upper(),
                "Status": model.approval_status.replace("_", " ").title(),
                "Last Reviewed": model.last_reviewed.strftime("%Y-%m-%d") if model.last_reviewed else "Never",
                "Compliance Tags": ", ".join(model.compliance_tags) if model.compliance_tags else "None"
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

    else:
        st.info("No models match the selected filters.")

    # Footer
    st.markdown("---")
    st.caption("AI Governance Toolkit - Chapter 1: Enterprise AI Governance Foundations")


if __name__ == "__main__":
    main()
