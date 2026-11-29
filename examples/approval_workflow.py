# examples/approval_workflow.py
from governance.schema import GovernanceMetadata, RiskTier

def attempt(action, *args):
    try:
        action(*args)
    except ValueError as err:
        print(f"Blocked: {err}")

model = GovernanceMetadata(model_id="credit-001", model_name="Credit Scorer",
                           owner="priya.shah", business_unit="Retail Lending",
                           risk_tier=RiskTier.HIGH)
attempt(model.approve, "j.doe")         # approval before review
model.submit_for_review("priya.shah")
attempt(model.approve, "priya.shah")    # owner approving own model
attempt(model.approve, "")              # anonymous approval
model.approve("j.doe")
print(f"Status: {model.approval_status.value}")
print(f"Audit entries: {len(model.audit_trail)}")
