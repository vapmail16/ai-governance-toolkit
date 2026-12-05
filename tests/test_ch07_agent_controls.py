"""Chapter 7 agent controls reproduce the outputs printed in the book."""

from datetime import datetime, timedelta

from governance.agents.args_gov import govern_arguments
from governance.agents.autonomy import EXAMPLE_AGENTS, assess_autonomy
from governance.agents.budget import RunBudget
from governance.agents.escalation import build_refund_graph
from governance.agents.memory import GovernedMemory, Principal
from governance.agents.scenarios import SCENARIOS, run_scenarios
from governance.agents.tool_output import EXAMPLE_RESULTS, screen_tool_output


def test_autonomy_levels_and_cap():
    got = [assess_autonomy(a) for a in EXAMPLE_AGENTS]
    assert got == [("autonomous", 6), ("conditional", 9), ("conditional", 9),
                   ("assisted", 15), ("conditional", 7)]


def _refund(amount, **kw):
    args = {"customer_id": "c1", "order_id": "o1", "currency": "GBP",
            "amount": amount, **kw}
    return govern_arguments("issue_refund", args, {"o1": "c1"})[0]


def test_argument_policy_bands():
    assert _refund("250.00") == "ALLOW"
    assert _refund("250.01") == "ESCALATE"
    assert _refund("5000.01") == "BLOCK"
    assert _refund(250.0) == "BLOCK"          # floats rejected
    assert _refund("-1") == "BLOCK"
    assert _refund("NaN") == "BLOCK"
    assert _refund("10", currency="XYZ") == "BLOCK"
    assert _refund("10", order_id="o2") == "BLOCK"
    assert govern_arguments("retrieve_doc", {"corpus": "hr"})[0] == "BLOCK"
    assert govern_arguments("send_email", {})[0] == "BLOCK"


def test_tool_output_screen_quarantines_poisoned_result():
    clean, poisoned = (screen_tool_output(s, t) for s, t in EXAMPLE_RESULTS)
    assert clean["status"] == "PASSED"
    assert poisoned["status"] == "QUARANTINED" and poisoned["matched"] == 3


def test_budget_halts_on_repeat():
    budget = RunBudget()
    verdicts = [budget.authorize("t", {"q": 1}, 0.04) for _ in range(4)]
    assert verdicts[-1] == "HALT: repeated identical call"
    assert budget.steps == 3          # the halted call was never charged


def test_memory_retention_redaction_and_isolation():
    day0 = datetime(2026, 3, 2)
    a, b = Principal("a", "t1"), Principal("b", "t1")
    adv_other = Principal("x", "t2", frozenset({"advisor"}))
    mem = GovernedMemory()
    assert mem.write(a, "a", "unknown", "x", day0).startswith("REJECTED")
    assert mem.write(b, "a", "session_note", "x", day0).startswith("DENIED")
    mem.write(a, "a", "session_note", "mail a@b.com", day0)
    assert mem.read(a, "a", day0) == ["mail [REDACTED_EMAIL]"]
    assert mem.read(b, "a", day0) == []
    assert mem.read(adv_other, "a", day0) == []
    assert mem.read(a, "a", day0 + timedelta(days=2)) == []
    assert len(mem.access_log) == 7


def test_escalation_routes_by_value():
    app = build_refund_graph()
    assert app.invoke({"amount": 120.0, "route": "", "audit_log": []})["route"] == "autonomous"
    assert app.invoke({"amount": 1800.0, "route": "", "audit_log": []})["route"] == "human_review"


def test_scenario_library_passes(capsys):
    assert run_scenarios() == len(SCENARIOS) == 8
    assert "scenarios passed: 8/8" in capsys.readouterr().out
