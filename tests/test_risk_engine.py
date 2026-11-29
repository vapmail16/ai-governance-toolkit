"""Tests for the Chapter 3 risk scoring engine."""

import pytest

from governance.risk_engine import CheckResult, RiskCheck, RiskScoringEngine


def _always_pass(meta) -> bool:
    return True


def _always_fail(meta) -> bool:
    return False


def test_single_passing_check_yields_full_score():
    engine = RiskScoringEngine()
    engine.register_check(
        RiskCheck(
            name="trivial",
            description="always passes",
            check_fn=_always_pass,
            weight=1.0,
            category="general",
            severity="low",
        )
    )
    out = engine.evaluate(object())
    assert out["risk_score"] == 100.0
    assert out["passed"] is True
    assert out["critical_failures"] == []
    assert len(out["details"]) == 1
    assert out["details"][0]["passed"] is True


def test_weighted_score_two_checks_one_fails():
    engine = RiskScoringEngine()
    engine.register_check(
        RiskCheck("a", "a", _always_pass, weight=1.0, category="x", severity="low")
    )
    engine.register_check(
        RiskCheck("b", "b", _always_fail, weight=3.0, category="x", severity="low")
    )
    out = engine.evaluate(object())
    assert out["risk_score"] == 25.0
    assert out["passed"] is False


def test_critical_failure_recorded():
    engine = RiskScoringEngine()
    engine.register_check(
        RiskCheck(
            "crit",
            "critical thing",
            _always_fail,
            weight=1.0,
            category="risk_tier",
            severity="critical",
        )
    )
    out = engine.evaluate(object())
    assert out["critical_failures"] == ["crit"]
    assert out["passed"] is False


def test_check_exception_becomes_failed_check_with_message():
    def boom(meta):
        raise RuntimeError("simulated bug")

    engine = RiskScoringEngine()
    engine.register_check(
        RiskCheck("bad", "raises", boom, weight=1.0, category="general", severity="medium")
    )
    out = engine.evaluate(object())
    assert out["passed"] is False
    detail = out["details"][0]
    assert detail["passed"] is False
    assert "RuntimeError" in detail["message"]
    assert "simulated bug" in detail["message"]


def test_clear_checks_removes_registered_checks():
    engine = RiskScoringEngine()
    engine.register_check(
        RiskCheck("x", "x", _always_pass, weight=1.0, category="general", severity="low")
    )
    engine.clear_checks()
    assert engine.evaluate(object())["risk_score"] == 0.0


def test_check_result_is_dataclass_fields():
    r = CheckResult(
        name="n",
        category="c",
        weight=1.0,
        passed=True,
        severity="low",
        message="ok",
    )
    assert r.name == "n"
    assert r.message == "ok"


def test_risk_check_rejects_bad_configuration():
    import pytest
    from governance.risk_engine import RiskCheck

    ok = lambda m: True  # noqa: E731
    for kwargs in ({"weight": 0}, {"weight": -1}, {"weight": float("inf")},
                   {"weight": "2"}, {"weight": True}, {"severity": "urgent"}):
        with pytest.raises(ValueError):
            RiskCheck("c", "d", ok, **kwargs)
    with pytest.raises(ValueError):
        RiskCheck("c", "d", None)
    RiskCheck("c", "d", ok)  # valid defaults pass
