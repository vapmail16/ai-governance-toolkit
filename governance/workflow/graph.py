"""LangGraph human-in-the-loop decision workflow (Chapter 5)."""

from __future__ import annotations

from typing import Any, Dict, Optional, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from governance.ethics.config import validator_from_config
from governance.ethics.transparency import build_review_packet

_validator = validator_from_config()


class DecisionState(TypedDict, total=False):
    request: Dict[str, Any]
    score: int
    verdict: str
    failures: list
    reviewer_action: Optional[str]
    outcome: str


def validate(state: DecisionState) -> Dict[str, Any]:
    result = _validator.evaluate(state["request"])
    return {
        "score": result["score"],
        "verdict": result["verdict"],
        "failures": result["failures"],
    }


def route(state: DecisionState) -> str:
    return "human_review" if state["verdict"] == "review" else "finalize"


def human_review(state: DecisionState) -> Dict[str, Any]:
    packet = build_review_packet(
        state["request"],
        {
            "score": state["score"],
            "verdict": state["verdict"],
            "failures": state.get("failures", []),
        },
    )
    action = interrupt(
        {
            "reason": "Ethical verdict requires human approval",
            "request": state["request"],
            "score": state["score"],
            "transparency": packet,
        }
    )
    return {"reviewer_action": action}


def finalize(state: DecisionState) -> Dict[str, Any]:
    if state["verdict"] == "block":
        outcome = "rejected_by_policy"
    elif state.get("reviewer_action"):
        outcome = f"reviewer_{state['reviewer_action']}"
    else:
        outcome = "auto_approved"
    return {"outcome": outcome}


def build_graph():
    """Compile the HITL workflow with an in-memory checkpointer."""
    b = StateGraph(DecisionState)
    b.add_node("validate", validate)
    b.add_node("human_review", human_review)
    b.add_node("finalize", finalize)
    b.add_edge(START, "validate")
    b.add_conditional_edges(
        "validate",
        route,
        {"human_review": "human_review", "finalize": "finalize"},
    )
    b.add_edge("human_review", "finalize")
    b.add_edge("finalize", END)
    return b.compile(checkpointer=MemorySaver())


def run_decision_once(
    request: Dict[str, Any],
    *,
    thread_id: str = "default",
) -> str:
    """
    Run the workflow to completion for allow/block paths (no human resume).
    Raises RuntimeError if the graph stops at an interrupt.
    """
    graph = build_graph()
    cfg = {"configurable": {"thread_id": thread_id}}
    result = graph.invoke({"request": request}, cfg)
    if isinstance(result, dict) and result.get("outcome"):
        return str(result["outcome"])
    snap = graph.get_state(cfg)
    if snap.next:
        raise RuntimeError(
            "Decision requires human review; resume with Command(resume=<action>)"
        )
    values = snap.values if snap.values else {}
    return str(values.get("outcome", "unknown"))
