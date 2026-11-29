"""Risk-tiered deployment sign-off matrix (Chapter 8, saved in the book as signoff.py)."""

REQUIRED_SIGNOFFS = {                      # who must approve, by risk tier
    "low":      {"model_owner"},
    "medium":   {"model_owner", "business_owner"},
    "high":     {"model_owner", "business_owner", "model_risk"},
    "critical": {"model_owner", "business_owner", "model_risk",
                 "compliance"},
}


def deployment_signoff(risk_tier, approvals):
    """Return whether a deployment has every sign-off its risk tier requires."""
    required = REQUIRED_SIGNOFFS[risk_tier]
    given = {role for role, approved in approvals.items() if approved}
    missing = sorted(required - given)
    return {"tier": risk_tier, "cleared": not missing, "missing": missing}
