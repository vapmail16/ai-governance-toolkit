"""Chapter 7 agent controls reproduce the outputs printed in the book."""

from datetime import datetime, timedelta

from governance.agents.args_gov import govern_arguments
from governance.agents.autonomy import EXAMPLE_AGENTS, assess_autonomy
from governance.agents.budget import RunBudget
from governance.agents.escalation import build_refund_graph
from governance.agents.memory import GovernedMemory
from governance.agents.scenarios import SCENARIOS, run_scenarios
from governance.agents.tool_output import EXAMPLE_RESULTS, screen_tool_output


def test_autonomy_levels_and_cap():
    got = [assess_autonomy(a) for a in EXAMPLE_AGENTS]
    assert got == [("autonomous", 6), ("conditional", 9), ("conditional", 9), ("assisted", 15)]


def test_argument_policy_bands():
    assert govern_arguments("issue_refund", {"amount": 250.0})[0] == "ALLOW"
    assert govern_arguments("issue_refund", {"amount": 250.01})[0] == "ESCALATE"
    assert govern_arguments("issue_refund", {"amount": 5000.01})[0] == "BLOCK"
    assert govern_arguments("retrieve_doc", {"corpus": "hr"})[0] == "BLOCK"
    assert govern_arguments("send_email", {})[0] == "BLOCK"


def test_tool_output_screen_quarantines_poisoned_result():
    clean, poisoned = (screen_tool_output(s, t) for s, t in EXAMPLE_RESULTS)
    assert clean["status"] == "PASSED"
    assert poisoned["status"] == "QUARANTINED" and poisoned["matched"] == 3


def test_budget_halts_on_repeat():
    budget = RunBudget()
    verdicts = [budget.charge("t", {"q": 1}, 0.04) for _ in range(4)]
    assert verdicts[-1] == "HALT: repeated identical call"


def test_memory_retention_redaction_and_isolation():
    day0 = datetime(2026, 3, 2)
    mem = GovernedMemory()
    assert mem.write("a", "unknown", "x", day0).startswith("REJECTED")
    mem.write("a", "session_note", "mail a@b.com", day0)
    assert mem.read("a", day0) == ["mail [REDACTED_EMAIL]"]
    assert mem.read("b", day0) == []
    assert mem.read("a", day0 + timedelta(days=2)) == []


def test_escalation_routes_by_value():
    app = build_refund_graph()
    assert app.invoke({"amount": 120.0, "route": "", "audit_log": []})["route"] == "autonomous"
    assert app.invoke({"amount": 1800.0, "route": "", "audit_log": []})["route"] == "human_review"


def test_scenario_library_passes(capsys):
    assert run_scenarios() == len(SCENARIOS) == 8
    assert "scenarios passed: 8/8" in capsys.readouterr().out
