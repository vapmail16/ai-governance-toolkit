"""Chapter 8: feature contract, governed A/B test, and sign-off matrix.

Run from the repository root:  python examples/ch08_integration_abtest_signoff.py
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from governance.deployment.ab_test import build_ab_scenario, run_governed_ab_test  # noqa: E402
from governance.deployment.integration import check_contract, governed_response  # noqa: E402
from governance.deployment.signoff import deployment_signoff  # noqa: E402

GOVERNANCE = {"model_id": "credit_default_classifier:v1", "risk_tier": "high",
              "owner": "credit-risk-oncall"}
DECIDED_AT = datetime(2026, 3, 2, 9, 30, tzinfo=timezone.utc)

requests = [
    {"source_system": "loan_origination", "income": 64000.0,
     "debt_to_income": 0.28, "months_employed": 52, "credit_lines": 6},
    {"source_system": "branch_mainframe", "income": "52000",
     "debt_to_income": 0.31, "months_employed": 48, "credit_lines": 4,
     "postcode": "SW1A 1AA"},
]
for payload in requests:
    errors = check_contract(payload)
    if errors:
        print(f"REJECTED from {payload['source_system']}:")
        for e in errors:
            print(f"  - {e}")
    else:
        print(f"ACCEPTED from {payload['source_system']}:")
        envelope = governed_response(payload, "approve", GOVERNANCE, DECIDED_AT)
        print(json.dumps(envelope, indent=2))

print()
labels, champion, chal_a, chal_b = build_ab_scenario()
for title, challenger in [("Challenger A: genuine improvement", chal_a),
                          ("Challenger B: accuracy gain from a wider approval population", chal_b)]:
    r = run_governed_ab_test(champion, challenger, labels)
    print(f"=== {title} ===")
    print(f"accuracy_gain: {r['accuracy_gain']}   approval_gap: {r['approval_gap']}   "
          f"guardrail_passed: {str(r['guardrail_passed']):<6} verdict: {r['verdict']}")

print()
pending = [
    ("fraud_alert_ranker", "medium",
     {"model_owner": True, "business_owner": True}),
    ("credit_default_classifier", "high",
     {"model_owner": True, "business_owner": True, "model_risk": False}),
    ("collections_prioritizer", "critical",
     {"model_owner": True, "business_owner": True, "model_risk": True,
      "compliance": True}),
]
for name, tier, approvals in pending:
    s = deployment_signoff(tier, approvals)
    status = "CLEARED" if s["cleared"] else "WAITING"
    print(f"{status}  {name:<26} tier={tier:<9} missing={s['missing']}")
