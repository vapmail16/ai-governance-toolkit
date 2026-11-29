"""Feature contract and governed response envelope (Chapter 8, saved in the book as integration.py)."""

from datetime import datetime, timezone

FEATURE_CONTRACT = {                       # registered with the model version
    "income": (float, 0.0, 5_000_000.0),
    "debt_to_income": (float, 0.0, 5.0),
    "months_employed": (int, 0, 720),
    "credit_lines": (int, 0, 100),
}


def check_contract(payload):
    """Validate an inbound request from a host system against the model's contract."""
    errors = []
    for name, (ftype, lo, hi) in FEATURE_CONTRACT.items():
        if name not in payload:
            errors.append(f"missing {name}")
        elif not isinstance(payload[name], ftype):
            errors.append(f"{name} expected {ftype.__name__}")
        elif not lo <= payload[name] <= hi:
            errors.append(f"{name}={payload[name]} outside [{lo}, {hi}]")
    extra = set(payload) - set(FEATURE_CONTRACT) - {"source_system"}
    errors += [f"unexpected field {f}" for f in sorted(extra)]
    return errors


def governed_response(payload, prediction, governance, decided_at=None):
    """Wrap a decision in the governance envelope every consumer receives."""
    decided_at = decided_at or datetime.now(timezone.utc)
    return {
        "decision": prediction,
        "model_id": governance["model_id"],
        "risk_tier": governance["risk_tier"],
        "owner": governance["owner"],
        "source_system": payload.get("source_system", "unknown"),
        "decided_at": decided_at.isoformat(),
    }
