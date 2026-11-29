"""
Chapter 2 fairness gate.

This gate wires fairness checks into governance approval status updates.
"""

from __future__ import annotations

from typing import Any, Sequence

from governance.fairness import run_disparate_impact_analysis, run_fairness_analysis
from governance.schema import ApprovalStatus, GovernanceMetadata


def evaluate_fairness_gate(
    model: Any,
    X_test: Any,
    y_test: Sequence[int],
    sensitive_features: Sequence[Any],
    df_test: Any,
    metadata: GovernanceMetadata,
) -> bool:
    """
    Run fairness checks and update model governance state.
    """
    y_pred = model.predict(X_test)

    fairness_result = run_fairness_analysis(
        y_true=y_test,
        y_pred=y_pred,
        sensitive_features=sensitive_features,
        metadata=metadata,
    )

    # Disparate impact on the model's predictions, not historical outcomes.
    df_scored = df_test.assign(predicted_approval=y_pred)
    di_result = run_disparate_impact_analysis(
        df=df_scored,
        prediction_col="predicted_approval",
        protected_col="gender",
        privileged_val=1,
        metadata=metadata,
    )

    all_pass = (
        not fairness_result["fairness_violation"] and not di_result["di_violation"]
    )

    metadata.fairness_results = {
        "fairness": fairness_result,
        "disparate_impact": di_result,
        "gate_passed": all_pass,
    }

    if all_pass:
        metadata.add_audit_entry("Fairness gate PASSED -- all thresholds met")
    else:
        metadata.approval_status = ApprovalStatus.UNDER_REVIEW
        metadata.add_audit_entry(
            "Fairness gate FAILED -- approval_status set to UNDER_REVIEW"
        )

    return all_pass
