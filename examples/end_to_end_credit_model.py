"""Chapter 10: one record through schema, risk engine, compliance, and gate.

Run from the repository root:  python examples/end_to_end_credit_model.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from governance.deployment.readiness import obligations_met, readiness_score  # noqa: E402
from governance.schema import GovernanceMetadata, RiskTier  # noqa: E402


def promote(m, min_score=80):                     # Chapter 8 deployment gate
    score = readiness_score(m)                     # Chapter 3 risk engine
    met = obligations_met(m)                       # Chapter 4 compliance mapping
    if score >= min_score and met:
        return f"PROMOTED {m.model_id} (readiness {score}%, obligations met)"
    return f"BLOCKED  {m.model_id} (readiness {score}%, obligations met={met})"


credit = GovernanceMetadata(                       # Chapter 1 metadata schema
    model_id="credit_v3", model_name="Credit default classifier",
    owner="risk.analytics@bank.example", business_unit="Retail Lending",
    risk_tier=RiskTier.HIGH, compliance_tags=["EU_AI_Act_high_risk", "SR_11-7"])
credit.submit_for_review(credit.owner)
credit.approve("model.risk@bank.example")

fraud = GovernanceMetadata(
    model_id="fraud_v1", model_name="Card fraud scorer", owner="unassigned",
    business_unit="Payments", risk_tier=RiskTier.HIGH)
fraud.add_audit_entry("Registered in the model inventory")

print("Integrated governed lifecycle")
for model in (credit, fraud):
    print(promote(model))
