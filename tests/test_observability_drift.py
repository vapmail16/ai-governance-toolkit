"""Tests for Chapter 6 drift verdict helpers."""

import numpy as np

from governance.monitoring.drift import (
    kolmogorov_smirnov_2samp,
    ks_verdict,
    population_stability_index,
    psi_verdict,
)


def test_psi_verdict_bands():
    assert psi_verdict(0.002) == "stable"
    assert psi_verdict(0.15) == "moderate shift, investigate"
    assert psi_verdict(0.437) == "significant drift, action required"


def test_ks_healthy_vs_shifted_windows():
    rng = np.random.default_rng(42)
    baseline = rng.normal(0, 1, size=3000)
    healthy = rng.normal(0, 1, size=3000)
    shifted = rng.normal(1.5, 1, size=3000)
    healthy_ks = kolmogorov_smirnov_2samp(baseline, healthy)
    shifted_ks = kolmogorov_smirnov_2samp(baseline, shifted)
    assert ks_verdict(healthy_ks["p_value"]) == "no_drift"
    assert ks_verdict(shifted_ks["p_value"]) == "drift"
    assert shifted_ks["ks_statistic"] > healthy_ks["ks_statistic"]
    assert population_stability_index(baseline, shifted) > 0.25
