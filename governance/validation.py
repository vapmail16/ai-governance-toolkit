"""Independent model validation with effective challenge (Chapter 3).

A validator who built, owns, or sponsors a model cannot validate it, and a
high or critical model cannot deploy without an independent opinion.
"""

from dataclasses import dataclass

OPINIONS = ("approve", "approve_with_conditions", "reject")
VALIDATION_REQUIRED = {"high", "critical"}


@dataclass(frozen=True)
class ModelUnderReview:
    model_id: str
    owner: str
    sponsor: str
    developers: tuple = ()


@dataclass(frozen=True)
class ValidationOpinion:
    model_id: str
    validator: str
    opinion: str
    conditions: tuple = ()

    def __post_init__(self):
        if self.opinion not in OPINIONS:
            raise ValueError(f"opinion must be one of {OPINIONS}")
        if self.opinion == "approve_with_conditions" and not self.conditions:
            raise ValueError("conditional approval needs conditions")


def record_opinion(model, validator, opinion, conditions=()):
    """Record an opinion; refuse a validator who is not independent."""
    conflicted = {model.owner, model.sponsor, *model.developers}
    if validator in conflicted:
        raise ValueError(f"{validator} is not independent of {model.model_id}")
    return ValidationOpinion(model.model_id, validator, opinion,
                             tuple(conditions))


def can_deploy(risk_tier, opinion):
    """Deployment decision that the validation opinion is able to block."""
    if risk_tier not in VALIDATION_REQUIRED:
        return True, "validation not required for tier"
    if opinion is None:
        return False, "no validation opinion on file"
    if opinion.opinion == "reject":
        return False, "rejected by independent validation"
    if opinion.opinion == "approve_with_conditions":
        n = len(opinion.conditions)
        return True, f"approved with {n} condition(s)"
    return True, "approved by independent validation"


if __name__ == "__main__":
    credit = ModelUnderReview("credit-001", owner="priya.shah",
                              sponsor="head.of.lending",
                              developers=("arjun.rao", "li.wei"))
    try:
        record_opinion(credit, "arjun.rao", "approve")
    except ValueError as err:
        print(f"Refused: {err}")
    opinion = record_opinion(
        credit, "mrm.validator", "approve_with_conditions",
        conditions=("monthly PSI review for six months",
                    "no use for small-business lending"))
    cases = [("credit-001", "critical", opinion),
             ("churn-007", "medium", None),
             ("pricing-11", "high", None),
             ("fraud-v2", "high",
              ValidationOpinion("fraud-v2", "mrm.validator", "reject"))]
    for model_id, tier, op in cases:
        ok, reason = can_deploy(tier, op)
        print(f"{model_id:<11} tier={tier:<9} deploy={str(ok):<5} {reason}")
