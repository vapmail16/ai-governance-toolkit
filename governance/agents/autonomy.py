"""Autonomy assessment for agents (Chapter 7, saved in the book as autonomy.py)."""

from dataclasses import dataclass

LEVELS = ['assisted', 'supervised', 'conditional', 'autonomous']


@dataclass
class AgentProfile:
    name: str
    reversibility: int      # 1 = easily undone, 3 = irreversible
    financial_impact: int   # 1 = none, 3 = moves money
    data_sensitivity: int   # 1 = public, 3 = regulated personal data
    external_reach: int     # 1 = internal only, 3 = acts on customers
    regulatory_exposure: int


def assess_autonomy(profile):
    scores = [profile.reversibility, profile.financial_impact,
              profile.data_sensitivity, profile.external_reach,
              profile.regulatory_exposure]
    total = sum(scores)
    # Any dimension at its maximum caps autonomy at 'conditional'.
    ceiling = 2 if max(scores) == 3 else 3
    if total <= 7:
        level = 3
    elif total <= 10:
        level = 2
    elif total <= 12:
        level = 1
    else:
        level = 0
    return LEVELS[min(level, ceiling)], total


EXAMPLE_AGENTS = [
    AgentProfile('policy_faq_assistant', 1, 1, 1, 2, 1),
    AgentProfile('portfolio_qa_agent', 1, 1, 3, 2, 2),
    AgentProfile('ticket_triage_agent', 2, 1, 2, 2, 2),
    AgentProfile('payment_release_agent', 3, 3, 3, 3, 3),
    AgentProfile('record_cleanup_agent', 3, 1, 1, 1, 1),
]

if __name__ == "__main__":
    for a in EXAMPLE_AGENTS:
        level, total = assess_autonomy(a)
        print(f"{a.name:<24} risk_points={total:>2}  max_level={level}")
