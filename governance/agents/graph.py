"""Linear governed pipeline (Chapter 7). See loop.py for the full loop."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, TypedDict

from langgraph.graph import END, StateGraph

from governance.agents.backends import GovernedLLM, StubLLM
from governance.agents.guardrails import input_guardrail, output_filter, tool_use_governor


class GovernedAgentState(TypedDict, total=False):
    query: str
    validated_query: str
    tool_calls: List[dict]
    response: str
    audit_log: List[str]
    governance_flags: List[str]


def plan_tools(state: GovernedAgentState) -> Dict[str, Any]:
    """Demo planner: propose read-only tool when input passed guardrails."""
    audit = list(state.get("audit_log", []))
    flags = list(state.get("governance_flags", []))
    if "INPUT_BLOCKED" in flags:
        audit.append("Planned 0 tool call(s)")
        return {"tool_calls": [], "audit_log": audit}
    validated = state.get("validated_query", "")
    tool_calls = [{"tool": "search_knowledge_base", "args": {"query": validated}}]
    audit.append(f"Planned {len(tool_calls)} tool call(s)")
    return {"tool_calls": tool_calls, "audit_log": audit}


def call_backend(
    state: GovernedAgentState,
    *,
    llm: Optional[GovernedLLM] = None,
) -> Dict[str, Any]:
    """Invoke model backend or return policy refusal when blocked."""
    audit = list(state.get("audit_log", []))
    flags = list(state.get("governance_flags", []))
    if "INPUT_BLOCKED" in flags:
        audit.append("Backend skipped: input blocked")
        return {
            "response": "Request blocked by governance policy.",
            "audit_log": audit,
        }
    if any(str(f).startswith("TOOL_BLOCKED") for f in flags):
        audit.append("Backend skipped: unauthorized tool")
        return {
            "response": "Request blocked by governance policy.",
            "audit_log": audit,
        }
    backend = llm or StubLLM()
    prompt = state.get("validated_query") or state.get("query", "")
    response = backend.invoke(prompt)
    audit.append("Backend invoked (governance layer unchanged across backends)")
    return {"response": response, "audit_log": audit}


def refuse(state: GovernedAgentState) -> Dict[str, Any]:
    audit = list(state.get("audit_log", []))
    audit.append("Refused before planning")
    return {"response": "Request blocked by governance policy.",
            "audit_log": audit}


def _make_call_backend_node(llm: Optional[GovernedLLM]):
    def node(state: GovernedAgentState) -> Dict[str, Any]:
        return call_backend(state, llm=llm)

    return node


def build_governed_graph(*, llm: Optional[GovernedLLM] = None):
    """Compile the governed agent pipeline as an inspectable LangGraph."""
    graph = StateGraph(GovernedAgentState)
    graph.add_node("input_guardrail", input_guardrail)
    graph.add_node("plan_tools", plan_tools)
    graph.add_node("govern_tools", tool_use_governor)
    graph.add_node("call_backend", _make_call_backend_node(llm))
    graph.add_node("output_filter", output_filter)
    graph.set_entry_point("input_guardrail")
    # Blocked input ends the run before the planner, model, or tools run.
    graph.add_node("refuse", refuse)
    graph.add_conditional_edges(
        "input_guardrail",
        lambda s: "refuse" if "INPUT_BLOCKED" in s.get("governance_flags", [])
        else "plan_tools")
    graph.add_edge("refuse", END)
    graph.add_edge("plan_tools", "govern_tools")
    graph.add_edge("govern_tools", "call_backend")
    graph.add_edge("call_backend", "output_filter")
    graph.add_edge("output_filter", END)
    return graph.compile()


def initial_state(query: str) -> GovernedAgentState:
    return {
        "query": query,
        "validated_query": "",
        "tool_calls": [],
        "response": "",
        "audit_log": [],
        "governance_flags": [],
    }


def run_governed_agent(
    query: str,
    *,
    llm: Optional[GovernedLLM] = None,
) -> Dict[str, Any]:
    """Run the full governed agent pipeline for one user query."""
    graph = build_governed_graph(llm=llm)
    return graph.invoke(initial_state(query))
