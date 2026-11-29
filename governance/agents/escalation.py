"""Value-based escalation graph (Chapter 7, saved in the book as escalation.py)."""

from typing import TypedDict, List
from langgraph.graph import StateGraph, END

ESCALATION_THRESHOLD = 250.00


class RefundState(TypedDict):
    amount: float
    route: str
    audit_log: List[str]


def assess_request(state):
    state['audit_log'].append(f"Request assessed: amount={state['amount']:.2f}")
    return state


def route_by_value(state):
    return 'escalate' if state['amount'] > ESCALATION_THRESHOLD else 'act'


def act_autonomously(state):
    state['route'] = 'autonomous'
    state['audit_log'].append('Refund issued by agent')
    return state


def escalate_to_human(state):
    state['route'] = 'human_review'
    state['audit_log'].append('Escalated: queued for advisor approval')
    return state


def build_refund_graph():
    graph = StateGraph(RefundState)
    graph.add_node('assess', assess_request)
    graph.add_node('act', act_autonomously)
    graph.add_node('escalate', escalate_to_human)
    graph.set_entry_point('assess')
    graph.add_conditional_edges('assess', route_by_value,
                                {'act': 'act', 'escalate': 'escalate'})
    graph.add_edge('act', END)
    graph.add_edge('escalate', END)
    return graph.compile()


if __name__ == "__main__":
    app = build_refund_graph()
    for amount in (120.00, 1800.00):
        result = app.invoke({'amount': amount, 'route': '', 'audit_log': []})
        print(f"amount={amount:.2f}  route={result['route']}")
        for entry in result['audit_log']:
            print(f"  - {entry}")
