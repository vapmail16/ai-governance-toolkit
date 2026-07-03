"""OpenTelemetry inference tracing with governance attributes (Chapter 6)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider


@dataclass(frozen=True)
class InferenceTraceContext:
    """Governance metadata carried on each inference span."""

    model_id: str
    risk_tier: str
    owner: str
    confidence: float
    model_version: str = "1"


def configure_tracer(
    *,
    service_name: str = "ai.governance.tracer",
    tracer_provider: Optional[TracerProvider] = None,
):
    """Install a tracer provider (defaults to a fresh in-process provider)."""
    provider = tracer_provider or TracerProvider()
    trace.set_tracer_provider(provider)
    return trace.get_tracer(service_name)


def traced_prediction(
    predict_fn: Callable[[Any], float],
    input_data: Any,
    metadata: InferenceTraceContext,
    *,
    tracer_provider: Optional[TracerProvider] = None,
) -> float:
    """Wrap one prediction with an OpenTelemetry span and governance attributes."""
    if tracer_provider is not None:
        trace.set_tracer_provider(tracer_provider)
    tracer = trace.get_tracer("ai.governance.tracer")
    with tracer.start_as_current_span("ai.inference") as span:
        span.set_attribute("model.id", metadata.model_id)
        span.set_attribute("model.version", metadata.model_version)
        span.set_attribute("model.risk_tier", metadata.risk_tier)
        span.set_attribute("model.owner", metadata.owner)
        prediction = float(predict_fn(input_data))
        span.set_attribute("prediction.value", prediction)
        span.set_attribute("prediction.confidence", float(metadata.confidence))
        return prediction


def span_attributes_from_exporter(spans) -> Dict[str, Any]:
    """Helper for tests: read attributes from the first finished span."""
    if not spans:
        return {}
    return dict(spans[0].attributes)
