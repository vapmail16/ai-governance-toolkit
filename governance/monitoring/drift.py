"""
Drift metrics for continuous monitoring (Chapter 3).

Population stability index (PSI) for numeric or binned features,
PSI-style drift on categorical predictions, and chi-square homogeneity
for label distributions without scipy.
"""

from __future__ import annotations

from typing import Dict, Iterable, Mapping, Optional, Union

import numpy as np
import pandas as pd


ArrayLike = Union[np.ndarray, pd.Series, Iterable[float]]


def population_stability_index(
    baseline: ArrayLike,
    current: ArrayLike,
    bins: int = 10,
    eps: float = 1e-6,
) -> float:
    """
    PSI between baseline and current samples using equal-width bins over combined range.

    Args:
        baseline: Reference distribution sample.
        current: Comparison sample.
        bins: Number of histogram bins.
        eps: Floor to avoid log(0).

    Returns:
        PSI value (chapter guideline: &lt;0.1 stable, 0.1–0.25 moderate, &gt;=0.25 significant).
    """
    base = pd.Series(np.asarray(baseline, dtype=float)).replace([np.inf, -np.inf], np.nan).dropna()
    curr = pd.Series(np.asarray(current, dtype=float)).replace([np.inf, -np.inf], np.nan).dropna()
    if base.empty or curr.empty:
        return 0.0
    low = float(min(base.min(), curr.min()))
    high = float(max(base.max(), curr.max()))
    if low == high:
        return 0.0
    breakpoints = np.linspace(low, high, bins + 1)
    breakpoints[0] = -np.inf
    breakpoints[-1] = np.inf
    base_counts, _ = np.histogram(base, bins=breakpoints)
    curr_counts, _ = np.histogram(curr, bins=breakpoints)
    base_dist = base_counts / max(base_counts.sum(), 1)
    curr_dist = curr_counts / max(curr_counts.sum(), 1)
    base_dist = np.maximum(base_dist.astype(float), eps)
    curr_dist = np.maximum(curr_dist.astype(float), eps)
    return float(np.sum((curr_dist - base_dist) * np.log(curr_dist / base_dist)))


def output_prediction_psi(
    baseline_labels: ArrayLike,
    current_labels: ArrayLike,
    categories: Optional[Iterable[str]] = None,
    eps: float = 1e-6,
) -> float:
    """
    PSI treating predicted labels as categorical distributions.

    Useful when predictions are discrete classes or bucketed scores.
    """
    base = pd.Series(baseline_labels).astype(str)
    curr = pd.Series(current_labels).astype(str)
    cats = list(categories) if categories is not None else sorted(set(base.unique()) | set(curr.unique()))
    base_counts = base.value_counts().reindex(cats, fill_value=0)
    curr_counts = curr.value_counts().reindex(cats, fill_value=0)
    base_dist = base_counts.to_numpy(dtype=float)
    curr_dist = curr_counts.to_numpy(dtype=float)
    base_dist = base_dist / max(base_dist.sum(), 1)
    curr_dist = curr_dist / max(curr_dist.sum(), 1)
    base_dist = np.maximum(base_dist, eps)
    curr_dist = np.maximum(curr_dist, eps)
    return float(np.sum((curr_dist - base_dist) * np.log(curr_dist / base_dist)))


def chi_squared_label_drift(
    baseline_counts: Mapping[str, int],
    current_counts: Mapping[str, int],
    eps: float = 1e-9,
) -> float:
    """
    Pearson chi-square statistic for homogeneity of two categorical distributions.

    Args:
        baseline_counts: Category -> count in baseline window.
        current_counts: Category -> count in current window.

    Returns:
        Chi-square statistic (larger = more divergence); interpret with domain thresholds.
    """
    cats = sorted(set(baseline_counts) | set(current_counts))
    obs_b = np.array([int(baseline_counts.get(c, 0)) for c in cats], dtype=float)
    obs_c = np.array([int(current_counts.get(c, 0)) for c in cats], dtype=float)
    table = np.vstack([obs_b, obs_c])
    row_sums = table.sum(axis=1)
    col_sums = table.sum(axis=0)
    total = table.sum()
    if total == 0:
        return 0.0
    expected = np.outer(row_sums, col_sums) / total
    diff = table - expected
    contrib = (diff ** 2) / np.maximum(expected, eps)
    return float(contrib.sum())
