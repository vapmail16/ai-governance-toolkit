"""
Chapter 2 fairness analysis helpers.

This module provides vendor-neutral fairness checks that can run locally
without requiring cloud platform services.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Sequence

from sklearn.metrics import accuracy_score

from governance.schema import GovernanceMetadata

try:
    from fairlearn.metrics import MetricFrame
    from fairlearn.metrics import demographic_parity_difference
    from fairlearn.metrics import equalized_odds_difference

    FAIRLEARN_AVAILABLE = True
except Exception:  # pragma: no cover - exercised in environments without fairlearn
    FAIRLEARN_AVAILABLE = False

try:
    from aif360.datasets import BinaryLabelDataset
    from aif360.metrics import BinaryLabelDatasetMetric

    AIF360_AVAILABLE = True
except Exception:  # pragma: no cover - exercised in environments without aif360
    AIF360_AVAILABLE = False


DPD_THRESHOLD = 0.1
EOD_THRESHOLD = 0.1
DI_THRESHOLD = 0.8


def _ensure_same_length(*values: Sequence[Any]) -> None:
    lengths = {len(v) for v in values}
    if len(lengths) != 1:
        raise ValueError("All input sequences must have the same length")


def _selection_rate(y_pred: Sequence[int], group_index: Sequence[int]) -> float:
    if not group_index:
        return 0.0
    positives = sum(1 for i in group_index if int(y_pred[i]) == 1)
    return positives / len(group_index)


def _true_positive_rate(
    y_true: Sequence[int], y_pred: Sequence[int], group_index: Sequence[int]
) -> float:
    positives = [i for i in group_index if int(y_true[i]) == 1]
    if not positives:
        return 0.0
    true_positives = sum(1 for i in positives if int(y_pred[i]) == 1)
    return true_positives / len(positives)


def _accuracy(y_true: Sequence[int], y_pred: Sequence[int], group_index: Sequence[int]) -> float:
    if not group_index:
        return 0.0
    correct = sum(1 for i in group_index if int(y_true[i]) == int(y_pred[i]))
    return correct / len(group_index)


def run_fairness_analysis(
    y_true: Sequence[int],
    y_pred: Sequence[int],
    sensitive_features: Sequence[Any],
    metadata: GovernanceMetadata,
    dpd_threshold: float = DPD_THRESHOLD,
    eod_threshold: float = EOD_THRESHOLD,
) -> Dict[str, Any]:
    """
    Calculate DPD, EOD, per-group accuracy, and violation flag.

    Thresholds default to 0.1, a common financial services starting point;
    pass the values set by the model's risk tier and governance policy.
    """
    _ensure_same_length(y_true, y_pred, sensitive_features)

    grouped_indices: Dict[Any, List[int]] = defaultdict(list)
    for idx, group in enumerate(sensitive_features):
        grouped_indices[group].append(idx)
    if not grouped_indices:
        raise ValueError("At least one sensitive feature group is required")

    if FAIRLEARN_AVAILABLE:
        metric_frame = MetricFrame(
            metrics={"accuracy": accuracy_score},
            y_true=y_true,
            y_pred=y_pred,
            sensitive_features=sensitive_features,
        )
        dpd = float(
            demographic_parity_difference(
                y_true=y_true, y_pred=y_pred, sensitive_features=sensitive_features
            )
        )
        eod = float(
            equalized_odds_difference(
                y_true=y_true, y_pred=y_pred, sensitive_features=sensitive_features
            )
        )
        by_group_raw = metric_frame.by_group.to_dict()
        accuracy_by_group = (
            by_group_raw.get("accuracy", {})
            if isinstance(by_group_raw, dict)
            else {}
        )
        by_group_accuracy = {
            str(group): round(float(value), 4)
            for group, value in accuracy_by_group.items()
        }
        overall_accuracy = float(metric_frame.overall["accuracy"])
        backend = "fairlearn"
    else:
        selection_rates = {
            group: _selection_rate(y_pred, index) for group, index in grouped_indices.items()
        }
        tpr_rates = {
            group: _true_positive_rate(y_true, y_pred, index)
            for group, index in grouped_indices.items()
        }
        by_group_accuracy = {
            str(group): round(_accuracy(y_true, y_pred, index), 4)
            for group, index in grouped_indices.items()
        }
        dpd = max(selection_rates.values()) - min(selection_rates.values())
        eod = max(tpr_rates.values()) - min(tpr_rates.values())
        overall_accuracy = _accuracy(y_true, y_pred, list(range(len(y_true))))
        backend = "fallback"

    result = {
        "demographic_parity_difference": round(float(dpd), 4),
        "equalized_odds_difference": round(float(eod), 4),
        "by_group_accuracy": by_group_accuracy,
        "overall_accuracy": round(float(overall_accuracy), 4),
        "fairness_violation": abs(dpd) > dpd_threshold or abs(eod) > eod_threshold,
        "metric_thresholds": {"dpd": dpd_threshold, "eod": eod_threshold},
        "calculation_backend": backend,
    }

    metadata.add_audit_entry(
        "Fairness: "
        f"dpd={result['demographic_parity_difference']:.4f} "
        f"eod={result['equalized_odds_difference']:.4f} "
        f"violation={result['fairness_violation']}"
    )

    return result


def run_disparate_impact_analysis(
    df: Any,
    prediction_col: str,
    protected_col: str,
    privileged_val: Any,
    metadata: GovernanceMetadata,
    di_threshold: float = DI_THRESHOLD,
) -> Dict[str, Any]:
    """
    Calculate disparate impact on the model's predictions.

    DI = P(favorable prediction|unprivileged) / P(favorable prediction|privileged)
    Pass the column holding the model's predictions, not historical outcomes,
    so the ratio reflects the model itself. The 0.8 default follows the
    four-fifths rule from US employment guidance.
    """
    label_col = prediction_col
    if label_col not in df.columns or protected_col not in df.columns:
        raise ValueError("Dataframe must contain label and protected columns")

    if AIF360_AVAILABLE:
        unprivileged_val = 1 - privileged_val if isinstance(privileged_val, int) else None
        dataset = BinaryLabelDataset(
            df=df,
            label_names=[label_col],
            protected_attribute_names=[protected_col],
        )
        metric = BinaryLabelDatasetMetric(
            dataset=dataset,
            unprivileged_groups=[{protected_col: unprivileged_val}]
            if unprivileged_val is not None
            else [{protected_col: 0}],
            privileged_groups=[{protected_col: privileged_val}],
        )
        di = float(metric.disparate_impact())
        backend = "aif360"
    else:
        unprivileged_val = 1 - privileged_val if isinstance(privileged_val, int) else None
        privileged = df[df[protected_col] == privileged_val]
        if unprivileged_val is None:
            unprivileged = df[df[protected_col] != privileged_val]
        else:
            unprivileged = df[df[protected_col] == unprivileged_val]
        if len(privileged) == 0:
            raise ValueError("Privileged group has no rows; cannot calculate disparate impact")
        privileged_positive_rate = float((privileged[label_col] == 1).mean())
        unprivileged_positive_rate = (
            float((unprivileged[label_col] == 1).mean()) if len(unprivileged) else 0.0
        )
        di = (
            unprivileged_positive_rate / privileged_positive_rate
            if privileged_positive_rate > 0
            else float("inf")
        )
        backend = "fallback"

    result = {
        "disparate_impact": round(float(di), 4),
        "di_violation": bool(di < di_threshold),
        "di_threshold": di_threshold,
        "calculation_backend": backend,
    }

    metadata.add_audit_entry(
        f"Disparate impact: di={result['disparate_impact']:.4f} "
        f"violation={result['di_violation']}"
    )
    return result
