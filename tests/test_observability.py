"""Tests for Chapter 6 observability — tracing, metrics, alerts."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from governance.observability.alerts import evaluate_alert_rules, load_alert_rules
from governance.observability.logging import GovernedLogger, log_prediction
from governance.observability.metrics import GovernanceMetrics
from governance.observability.snapshot import build_metrics_snapshot
from governance.observability.tracing import InferenceTraceContext, traced_prediction


def test_traced_prediction_sets_governance_span_attributes():
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    ctx = InferenceTraceContext(
        model_id="credit-risk-v7",
        risk_tier="high",
        owner="risk-analytics",
    )

    def predict(_):  # stub model: score and the probability of the predicted class
        return 0.73, 0.87

    out = traced_prediction(predict, {"income": 52000}, ctx, tracer_provider=provider)
    assert out == 0.73
    spans = exporter.get_finished_spans()
    assert len(spans) == 1
    attrs = dict(spans[0].attributes)
    assert attrs["model.id"] == "credit-risk-v7"
    assert attrs["model.risk_tier"] == "high"
    assert attrs["prediction.value"] == 0.73
    assert attrs["prediction.confidence"] == 0.87


def test_governance_metrics_prometheus_exposition():
    metrics = GovernanceMetrics()
    metrics.record_inference("credit-risk-v7", "high", count=2)
    metrics.set_drift_psi("credit-risk-v7", 0.437)
    metrics.observe_latency("credit-risk-v7", 0.12)
    payload = metrics.expose().decode()
    assert 'ai_inferences_total{model_id="credit-risk-v7",risk_tier="high"} 2.0' in payload
    assert 'ai_drift_psi{model_id="credit-risk-v7"} 0.437' in payload
    assert "ai_inference_latency_seconds" in payload


def test_evaluate_alert_rules_fires_chapter_example():
    rules = load_alert_rules(Path(__file__).resolve().parents[1] / "fixtures" / "ch06" / "alert_rules.yaml")
    snapshot = {
        "drift_psi": 0.437,
        "accuracy": 0.78,
        "p95_latency": 0.31,
    }
    fired = evaluate_alert_rules(snapshot, rules)
    names = {f["rule"] for f in fired}
    assert names == {"drift_psi_high", "accuracy_floor", "latency_ceiling"}
    drift = next(f for f in fired if f["rule"] == "drift_psi_high")
    assert drift["severity"] == "critical"
    assert drift["owner"] == "risk-analytics"


def test_build_metrics_snapshot_healthy_vs_shifted():
    rng = np.random.default_rng(7)
    baseline = rng.normal(0, 1, size=2000)
    healthy = rng.normal(0, 1, size=2000)
    shifted = rng.normal(1.5, 1, size=2000)
    healthy_snap = build_metrics_snapshot(baseline, healthy, latencies=[0.1, 0.12, 0.09])
    shifted_snap = build_metrics_snapshot(baseline, shifted, latencies=[0.31, 0.28, 0.32])
    assert healthy_snap["psi_verdict"] == "stable"
    assert shifted_snap["psi_verdict"] == "significant drift, action required"
    assert shifted_snap["ks_verdict"] == "drift"


def test_governed_logger_redacts_sensitive_fields(tmp_path):
    path = tmp_path / "predictions.jsonl"
    logger = GovernedLogger(path, redact_fields={"ssn"})
    entry = log_prediction(
        logger,
        trace_id="trace-1",
        model_id="credit-risk-v7",
        model_version="7.1",
        features={"income": 50000, "ssn": "123-45-6789"},
        prediction=0.8,
        confidence=0.9,
    )
    assert entry.features["ssn"] == "[REDACTED]"
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    stored = json.loads(lines[0])
    assert stored["features"]["ssn"] == "[REDACTED]"
