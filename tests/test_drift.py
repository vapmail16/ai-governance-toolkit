"""Tests for drift helpers."""

import numpy as np
import pandas as pd

from governance.monitoring.drift import (
    chi_squared_label_drift,
    output_prediction_psi,
    population_stability_index,
)


def test_psi_identical_samples_zero():
    rng = np.random.default_rng(42)
    base = rng.normal(size=500)
    psi = population_stability_index(base, base)
    assert psi == 0.0


def test_output_prediction_psi_shifted_distribution():
    base = ["a"] * 90 + ["b"] * 10
    current = ["a"] * 50 + ["b"] * 50
    psi = output_prediction_psi(base, current)
    assert psi > 0.2


def test_chi_squared_homogeneity_same_distribution_low_stat():
    baseline = {"yes": 40, "no": 60}
    current = {"yes": 41, "no": 59}
    stat = chi_squared_label_drift(baseline, current)
    assert stat < 1.0


def test_psi_handles_single_value_constant_series():
    s = pd.Series([1.0, 1.0, 1.0])
    assert population_stability_index(s, s) == 0.0
