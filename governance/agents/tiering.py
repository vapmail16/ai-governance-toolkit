"""Agentic risk tiering: start from the use-case tier, then uplift (Chapter 7)."""

from dataclasses import dataclass

TIERS = ["low", "medium", "high", "critical"]
AGENTIC_DIMENSIONS = ("autonomy", "action_space", "reversibility",
                      "access", "external_exposure", "composition")


@dataclass
class AgentRiskProfile:
    name: str
    use_case_tier: str      # tier from the Chapter 3 classification
    autonomy: int           # 1 = suggests only, 3 = acts with no human
    action_space: int       # 1 = read-only, 3 = writes, pays, or sends
    reversibility: int      # 1 = reversible, 3 = irreversible, systemic
    access: int             # 1 = own scoped identity, 3 = user's rights
    external_exposure: int  # 1 = closed inputs, 3 = web, email, or files
    composition: int        # 1 = single agent, 3 = third-party chains


def tier_agent(profile):
    """Uplift one tier for any high dimension, two tiers for three or more."""
    base = TIERS.index(profile.use_case_tier)
    high = [d for d in AGENTIC_DIMENSIONS if getattr(profile, d) == 3]
    uplift = 0 if not high else (1 if len(high) < 3 else 2)
    return TIERS[min(base + uplift, len(TIERS) - 1)], high


EXAMPLE_AGENTS = [
    AgentRiskProfile("policy_faq_assistant", "low", 1, 1, 1, 1, 2, 1),
    AgentRiskProfile("portfolio_qa_agent", "medium", 2, 1, 1, 3, 2, 1),
    AgentRiskProfile("email_triage_agent", "medium", 2, 2, 2, 2, 3, 1),
    AgentRiskProfile("payment_release_agent", "high", 3, 3, 3, 2, 2, 1),
]

if __name__ == "__main__":
    for a in EXAMPLE_AGENTS:
        tier, high = tier_agent(a)
        print(f"{a.name:<22} use_case={a.use_case_tier:<7} agent_tier={tier}")
        if high:
            print(f"{'':<22} uplifted by: {', '.join(high)}")
