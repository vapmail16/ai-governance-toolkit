"""Tests for CI gate thresholds."""

from governance.ci_gate import evaluate_gate


def test_gate_passes_clean_report():
    report = {
        "risk_score": 95.0,
        "critical_failures": [],
        "details": [
            {"passed": True},
            {"passed": True},
            {"passed": False},
        ],
    }
    ok, reasons = evaluate_gate(report)
    assert ok is True
    assert reasons == []


def test_gate_fails_on_critical():
    report = {
        "risk_score": 100.0,
        "critical_failures": ["approval_not_rejected"],
        "details": [],
    }
    ok, reasons = evaluate_gate(report)
    assert ok is False


def test_gate_fails_low_score():
    report = {
        "risk_score": 70.0,
        "critical_failures": [],
        "details": [{"passed": True}],
    }
    ok, reasons = evaluate_gate(report)
    assert ok is False


def test_gate_fails_too_many_failures():
    report = {
        "risk_score": 90.0,
        "critical_failures": [],
        "details": [
            {"passed": False},
            {"passed": False},
            {"passed": False},
            {"passed": False},
        ],
    }
    ok, reasons = evaluate_gate(report, max_failed_checks=3)
    assert ok is False


def test_gate_fails_when_label_chi2_exceeds_cap():
    report = {
        "risk_score": 95.0,
        "critical_failures": [],
        "details": [{"passed": True}],
        "label_drift_chi2": 99.0,
    }
    ok, reasons = evaluate_gate(report, max_label_chi2=30.0)
    assert ok is False
    assert any("chi-square" in r for r in reasons)


def test_gate_ignores_chi2_when_cap_not_configured():
    report = {
        "risk_score": 95.0,
        "critical_failures": [],
        "details": [{"passed": True}],
        "label_drift_chi2": 999.0,
    }
    ok, reasons = evaluate_gate(report)
    assert ok is True


def test_gate_ignores_absent_chi2_when_cap_set():
    report = {
        "risk_score": 95.0,
        "critical_failures": [],
        "details": [{"passed": True}],
    }
    ok, reasons = evaluate_gate(report, max_label_chi2=10.0)
    assert ok is True
