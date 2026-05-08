"""
Offline monitoring loop: attach drift metrics from CSV / exports, then re-score.

No schedulers or cloud APIs — suitable for batch jobs and local demos.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Tuple, Union

import pandas as pd

from governance.default_checks import build_default_engine
from governance.monitoring.drift import (
    chi_squared_label_drift,
    output_prediction_psi,
    population_stability_index,
)
from governance.monitoring.evidently_stub import merge_evidently_metrics_into_metadata
from governance.risk_engine import RiskScoringEngine
from governance.schema import GovernanceMetadata

PathLike = Union[str, Path]


def compute_psi_for_numeric_column(
    baseline_csv: PathLike,
    current_csv: PathLike,
    column: str,
    *,
    bins: int = 10,
) -> float:
    baseline = pd.read_csv(baseline_csv)
    current = pd.read_csv(current_csv)
    if column not in baseline.columns or column not in current.columns:
        raise ValueError(f"Column '{column}' missing from baseline or current CSV")
    return population_stability_index(baseline[column], current[column], bins=bins)


def compute_output_psi_from_prediction_columns(
    baseline_predictions_csv: PathLike,
    current_predictions_csv: PathLike,
    column: str,
) -> float:
    b = pd.read_csv(baseline_predictions_csv)
    c = pd.read_csv(current_predictions_csv)
    if column not in b.columns or column not in c.columns:
        raise ValueError(f"Prediction column '{column}' missing from CSV")
    return output_prediction_psi(b[column], c[column])


def compute_label_chi2_from_counts_payload(payload: Mapping[str, Any]) -> float:
    """Pearson chi-square from baseline/current label histograms."""
    base = payload.get("baseline")
    cur = payload.get("current")
    if not isinstance(base, dict) or not isinstance(cur, dict):
        raise ValueError("label counts payload requires 'baseline' and 'current' object mappings")
    b_counts = {str(k): int(v) for k, v in base.items()}
    c_counts = {str(k): int(v) for k, v in cur.items()}
    return chi_squared_label_drift(b_counts, c_counts)


def offline_reassessment_report(
    metadata: GovernanceMetadata,
    *,
    baseline_features_csv: Optional[PathLike] = None,
    current_features_csv: Optional[PathLike] = None,
    feature_column_for_psi: Optional[str] = None,
    baseline_predictions_csv: Optional[PathLike] = None,
    current_predictions_csv: Optional[PathLike] = None,
    prediction_column: Optional[str] = None,
    evidently_export_json: Optional[PathLike] = None,
    label_counts_json: Optional[PathLike] = None,
    psi_bins: int = 10,
    engine: Optional[RiskScoringEngine] = None,
) -> Tuple[GovernanceMetadata, Dict[str, Any]]:
    """
    Merge drift signals into metadata (immutable copy) and run the default risk engine.

    Precedence when multiple sources set the same field: numeric feature PSI and prediction
    PSI from CSV override values from an Evidently-style JSON export for that field.
    Label chi-square is merged independently into output_label_drift_chi2.
    """
    meta = metadata.model_copy(deep=True)
    updates: Dict[str, Any] = {}

    if evidently_export_json is not None:
        payload = json.loads(Path(evidently_export_json).read_text(encoding="utf-8"))
        meta = merge_evidently_metrics_into_metadata(meta, payload)

    if baseline_features_csv and current_features_csv and feature_column_for_psi:
        psi = compute_psi_for_numeric_column(
            baseline_features_csv,
            current_features_csv,
            feature_column_for_psi,
            bins=psi_bins,
        )
        updates["current_input_psi"] = psi

    if baseline_predictions_csv and current_predictions_csv and prediction_column:
        opi = compute_output_psi_from_prediction_columns(
            baseline_predictions_csv,
            current_predictions_csv,
            prediction_column,
        )
        updates["current_output_psi"] = opi

    if label_counts_json is not None:
        lc_payload = json.loads(Path(label_counts_json).read_text(encoding="utf-8"))
        updates["output_label_drift_chi2"] = compute_label_chi2_from_counts_payload(lc_payload)

    if updates:
        meta = meta.model_copy(update=updates)

    scorer = engine or build_default_engine()
    report = scorer.evaluate(meta)
    if meta.output_label_drift_chi2 is not None:
        report["label_drift_chi2"] = meta.output_label_drift_chi2
    return meta, report
