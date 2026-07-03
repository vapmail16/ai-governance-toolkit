"""Prometheus governance metrics exposition (Chapter 6)."""

from __future__ import annotations

from typing import Iterable, Optional

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, generate_latest


class GovernanceMetrics:
    """Registers AI governance counters, gauges, and histograms for Prometheus scrape."""

    def __init__(self, registry: Optional[CollectorRegistry] = None) -> None:
        self.registry = registry or CollectorRegistry()
        self.inferences = Counter(
            "ai_inferences_total",
            "Total inferences",
            ["model_id", "risk_tier"],
            registry=self.registry,
        )
        self.drift_psi = Gauge(
            "ai_drift_psi",
            "Current PSI drift score",
            ["model_id"],
            registry=self.registry,
        )
        self.accuracy = Gauge(
            "ai_model_accuracy",
            "Rolling accuracy estimate",
            ["model_id"],
            registry=self.registry,
        )
        self.latency = Histogram(
            "ai_inference_latency_seconds",
            "Inference latency",
            ["model_id"],
            buckets=(0.05, 0.1, 0.25, 0.5, 1.0),
            registry=self.registry,
        )

    def record_inference(self, model_id: str, risk_tier: str, count: int = 1) -> None:
        self.inferences.labels(model_id, risk_tier).inc(count)

    def set_drift_psi(self, model_id: str, psi: float) -> None:
        self.drift_psi.labels(model_id).set(float(psi))

    def set_accuracy(self, model_id: str, accuracy: float) -> None:
        self.accuracy.labels(model_id).set(float(accuracy))

    def observe_latency(self, model_id: str, seconds: float) -> None:
        self.latency.labels(model_id).observe(float(seconds))

    def observe_latencies(self, model_id: str, seconds: Iterable[float]) -> None:
        for value in seconds:
            self.observe_latency(model_id, value)

    def expose(self) -> bytes:
        """Render Prometheus text exposition format."""
        return generate_latest(self.registry)
