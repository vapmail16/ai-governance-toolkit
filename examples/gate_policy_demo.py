# examples/gate_policy_demo.py
from governance.gate_policy import gate_decision
def report(score, failed, critical=()):
    details = [{"passed": False}] * failed + [{"passed": True}] * 5
    return {"risk_score": score, "critical_failures": list(critical),
            "details": details}
cases = [("credit-001", report(92, 0), "critical"),
         ("credit-002", report(84, 1), "critical"),
         ("churn-007", report(81, 4), "medium"),
         ("chatbot-03", report(88, 1), None),
         ("pricing-11", report(95, 1, ["human_oversight"]), "high")]
for model_id, result, tier in cases:
    print(f"{model_id:<11} tier={str(tier):<9} score={result['risk_score']:<3}"
          f" -> {gate_decision(result, tier)}")
