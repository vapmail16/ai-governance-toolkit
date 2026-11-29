"""Independent validation (Ch 3), GenAI tracing (Ch 6), and agentic tiering (Ch 7)."""

import pytest

from governance.agents.tiering import EXAMPLE_AGENTS, AgentRiskProfile, tier_agent
from governance.validation import (ModelUnderReview, ValidationOpinion, can_deploy,
                                   record_opinion)


def test_validator_must_be_independent():
    m = ModelUnderReview("m", owner="o", sponsor="s", developers=("d",))
    for person in ("o", "s", "d"):
        with pytest.raises(ValueError, match="not independent"):
            record_opinion(m, person, "approve")
    assert record_opinion(m, "v", "approve").validator == "v"


def test_conditional_approval_needs_conditions():
    with pytest.raises(ValueError, match="needs conditions"):
        ValidationOpinion("m", "v", "approve_with_conditions")


def test_validation_can_block_deployment():
    assert can_deploy("high", None)[0] is False
    assert can_deploy("critical", ValidationOpinion("m", "v", "reject"))[0] is False
    assert can_deploy("low", None)[0] is True


def test_agent_tier_uplift():
    got = [tier_agent(a)[0] for a in EXAMPLE_AGENTS]
    assert got == ["low", "high", "high", "critical"]
    capped = AgentRiskProfile("x", "critical", 3, 3, 3, 3, 3, 3)
    assert tier_agent(capped)[0] == "critical"


def test_genai_spans_follow_semantic_conventions():
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    from governance.observability.genai_tracing import _llm, _retrieve, traced_agent_turn

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    traced_agent_turn(provider.get_tracer("t"), "a", "ibm.watsonx.ai", "m", "q",
                      _retrieve, _llm, risk_tier="high")
    ops = {s.attributes["gen_ai.operation.name"] for s in exporter.get_finished_spans()}
    assert ops == {"invoke_agent", "execute_tool", "chat"}
    chat = [s for s in exporter.get_finished_spans() if s.name.startswith("chat")][0]
    assert chat.attributes["gen_ai.usage.input_tokens"] == 412
