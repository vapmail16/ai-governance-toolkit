"""HTML risk report template."""

from governance.default_checks import build_default_engine
from governance.risk_reporting import render_html_report
from governance.schema import ApprovalStatus, GovernanceMetadata, RiskTier


def test_render_html_contains_scores_and_table_rows():
    meta = GovernanceMetadata(
        model_id="html-demo",
        model_name="HTML Demo",
        owner="o@c.com",
        business_unit="BU",
        risk_tier=RiskTier.MEDIUM,
        approval_status=ApprovalStatus.APPROVED,
        description="narrative " * 15,
        training_data_sources=["ds"],
        audit_trail=["x"],
    )
    report = build_default_engine().evaluate(meta)
    report["model_id"] = meta.model_id
    report["model_name"] = meta.model_name
    report["label_drift_chi2"] = 2.5
    html = render_html_report(report)
    assert "HTML Demo" in html
    assert "Composite score" in html
    assert "Check details" in html
    assert "2.5000" in html
