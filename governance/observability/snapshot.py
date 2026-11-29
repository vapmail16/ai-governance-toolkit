"""Metrics snapshot assembly for dashboards and alerts (Chapter 6)."""

from __future__ import annotations

from typing import Any, Dict, Iterable, Mapping, Optional, Union

import numpy as np

from governance.monitoring.drift import (
    kolmogorov_smirnov_2samp,
    ks_verdict,
    population_stability_index,
    psi_verdict,
)

ArrayLike = Union[np.ndarray, Iterable[float]]


def build_metrics_snapshot(
    baseline: ArrayLike,
    production: ArrayLike,
    *,
    latencies: Optional[Iterable[float]] = None,
    accuracy: Optional[float] = None,
    accuracy_as_of: Optional[str] = None,
    throughput: Optional[float] = None,
    previous_psi: Optional[float] = None,
    bins: int = 10,
) -> Dict[str, Any]:
    """Build a governance metrics snapshot from production window samples."""
    base = np.asarray(list(baseline), dtype=float)
    prod = np.asarray(list(production), dtype=float)
    psi = population_stability_index(base, prod, bins=bins)
    ks = kolmogorov_smirnov_2samp(base, prod)
    latency_list = list(latencies or [])
    p95 = float(np.percentile(latency_list, 95)) if latency_list else 0.0
    snap: Dict[str, Any] = {
        "psi": round(psi, 4),
        "drift_psi": round(psi, 4),
        "psi_verdict": psi_verdict(psi),
        "ks_statistic": round(ks["ks_statistic"], 4),
        "ks_p_value": round(ks["p_value"], 6),
        "ks_verdict": ks_verdict(ks["p_value"]),
        "accuracy": accuracy if accuracy is not None else None,
        # Ground truth arrives late, so accuracy is never live: keep its date.
        "accuracy_as_of": accuracy_as_of,
        "p95_latency": round(p95, 4),
        "throughput": throughput,
        "psi_delta": round(psi - previous_psi, 4) if previous_psi is not None else None,
        "bucket_contributions": _psi_bucket_contributions(base, prod, bins=bins),
    }
    return snap


def _psi_bucket_contributions(
    baseline: np.ndarray,
    production: np.ndarray,
    *,
    bins: int = 10,
    eps: float = 1e-6,
) -> Dict[str, float]:
    """Per-bucket PSI contributions for dashboard bar charts."""
    if baseline.size == 0 or production.size == 0:
        return {}
    low = float(min(baseline.min(), production.min()))
    high = float(max(baseline.max(), production.max()))
    if low == high:
        return {"bucket_0": 0.0}
    breakpoints = np.linspace(low, high, bins + 1)
    breakpoints[0] = -np.inf
    breakpoints[-1] = np.inf
    base_counts, _ = np.histogram(baseline, bins=breakpoints)
    prod_counts, _ = np.histogram(production, bins=breakpoints)
    base_dist = np.maximum(base_counts / max(base_counts.sum(), 1), eps)
    prod_dist = np.maximum(prod_counts / max(prod_counts.sum(), 1), eps)
    contrib = (prod_dist - base_dist) * np.log(prod_dist / base_dist)
    return {f"bucket_{i}": round(float(v), 4) for i, v in enumerate(contrib)}


def snapshot_from_csv_column(
    baseline_csv: str,
    production_csv: str,
    column: str,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Load numeric column from CSV paths and build a snapshot."""
    import pandas as pd

    base = pd.read_csv(baseline_csv)[column].dropna().to_numpy()
    prod = pd.read_csv(production_csv)[column].dropna().to_numpy()
    return build_metrics_snapshot(base, prod, **kwargs)
