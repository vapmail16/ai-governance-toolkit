"""Offline monitoring / reassessment pipeline (no external services)."""

from pathlib import Path

import pandas as pd

from governance.default_checks import build_default_engine
from governance.monitoring.reassessment import (
    compute_label_chi2_from_counts_payload,
    compute_output_psi_from_prediction_columns,
    compute_psi_for_numeric_column,
    offline_reassessment_report,
)
from governance.schema import ApprovalStatus, GovernanceMetadata, RiskTier


def test_compute_psi_numeric_columns(tmp_path: Path):
    base = pd.DataFrame({"f": [1.0, 1.1, 1.2, 1.0]})
    cur = pd.DataFrame({"f": [1.0, 1.05, 1.15, 1.0]})
    b_path = tmp_path / "b.csv"
    c_path = tmp_path / "c.csv"
    base.to_csv(b_path, index=False)
    cur.to_csv(c_path, index=False)
    psi = compute_psi_for_numeric_column(b_path, c_path, "f")
    assert psi >= 0.0


def test_compute_output_psi_from_predictions(tmp_path: Path):
    b = pd.DataFrame({"pred": ["a"] * 80 + ["b"] * 20})
    c = pd.DataFrame({"pred": ["a"] * 40 + ["b"] * 60})
    bp = tmp_path / "bp.csv"
    cp = tmp_path / "cp.csv"
    b.to_csv(bp, index=False)
    c.to_csv(cp, index=False)
    psi = compute_output_psi_from_prediction_columns(bp, cp, "pred")
    assert psi > 0.1


def test_offline_reassessment_merges_psi_and_scores(tmp_path: Path):
    base = pd.DataFrame({"score": [600 + i for i in range(40)]})
    cur = pd.DataFrame({"score": [620 + i for i in range(40)]})
    b_path = tmp_path / "bl.csv"
    c_path = tmp_path / "cu.csv"
    base.to_csv(b_path, index=False)
    cur.to_csv(c_path, index=False)

    meta = GovernanceMetadata(
        model_id="x",
        model_name="x",
        owner="o@c.com",
        business_unit="BU",
        risk_tier=RiskTier.MEDIUM,
        description="description text long enough for fifty character documentation minimum.",
        training_data_sources=["t"],
        audit_trail=["e"],
        approval_status=ApprovalStatus.APPROVED,
    )
    updated, report = offline_reassessment_report(
        meta,
        baseline_features_csv=b_path,
        current_features_csv=c_path,
        feature_column_for_psi="score",
    )
    assert updated.current_input_psi is not None
    assert "risk_score" in report
    assert report == build_default_engine().evaluate(updated)


def test_offline_reassessment_with_evidently_json(tmp_path: Path):
    exp = tmp_path / "ev.json"
    exp.write_text('{"input_psi": 0.05, "output_psi": 0.04}', encoding="utf-8")
    meta = GovernanceMetadata(
        model_id="y",
        model_name="y",
        owner="o@c.com",
        business_unit="BU",
        risk_tier=RiskTier.MEDIUM,
        description="description text long enough for fifty character documentation minimum.",
        training_data_sources=["t"],
        audit_trail=["e"],
        approval_status=ApprovalStatus.APPROVED,
    )
    updated, report = offline_reassessment_report(meta, evidently_export_json=exp)
    assert updated.current_input_psi == 0.05
    assert updated.current_output_psi == 0.04
    assert "risk_score" in report


def test_compute_label_chi2_payload():
    chi = compute_label_chi2_from_counts_payload(
        {"baseline": {"a": 50, "b": 50}, "current": {"a": 45, "b": 55}}
    )
    assert chi >= 0.0


def test_offline_reassessment_label_counts_repo_fixture():
    root = Path(__file__).resolve().parents[1]
    lc = root / "data" / "ch03_label_counts.json"
    meta = GovernanceMetadata(
        model_id="lc",
        model_name="lc",
        owner="o@c.com",
        business_unit="BU",
        risk_tier=RiskTier.MEDIUM,
        description="description text long enough for fifty character documentation minimum.",
        training_data_sources=["t"],
        audit_trail=["e"],
        approval_status=ApprovalStatus.APPROVED,
    )
    updated, report = offline_reassessment_report(meta, label_counts_json=lc)
    assert updated.output_label_drift_chi2 is not None
    assert report.get("label_drift_chi2") == updated.output_label_drift_chi2
