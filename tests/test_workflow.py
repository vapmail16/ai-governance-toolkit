"""Tests for Chapter 5 LangGraph HITL workflow."""

import pytest

from governance.ethics.review import record_review
from governance.workflow.graph import build_graph, run_decision_once
from governance.workflow.review_store import ReviewStore


def test_finalize_outcomes_without_langgraph_interrupt():
    """Low-risk decision auto-approves through the graph."""
    outcome = run_decision_once(
        {"factors_used": ["income"], "fairness_gap": 0.03, "confidence": 0.90},
        thread_id="test-auto",
    )
    assert outcome == "auto_approved"


def test_blocked_decision_rejected_by_policy():
    outcome = run_decision_once(
        {"factors_used": ["income", "gender"], "fairness_gap": 0.02, "confidence": 0.95},
        thread_id="test-block",
    )
    assert outcome == "rejected_by_policy"


def test_review_path_interrupt_and_resume():
    pytest.importorskip("langgraph")
    from langgraph.types import Command

    graph = build_graph()
    cfg = {"configurable": {"thread_id": "test-hitl-resume"}}
    request = {"factors_used": ["income"], "fairness_gap": 0.22, "confidence": 0.61, "domain": "credit_scoring"}

    first = graph.invoke({"request": request}, cfg)
    assert "__interrupt__" in first or graph.get_state(cfg).next

    second = graph.invoke(Command(resume="approve"), cfg)
    assert second.get("outcome") == "reviewer_approve"


def test_review_store_persists(tmp_path):
    path = tmp_path / "reviews.jsonl"
    store = ReviewStore(path)
    rec = record_review("x", 50, "review", "bob@co.com", "approve", "verified")
    store.append(rec)
    loaded = store.list_records()
    assert len(loaded) == 1
    assert loaded[0].reviewer == "bob@co.com"
