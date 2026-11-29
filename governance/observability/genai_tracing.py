"""Trace an agent turn with OpenTelemetry GenAI semantic conventions (Chapter 6)."""

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter


def traced_agent_turn(tracer, agent_name, provider, model, question,
                      retrieve_fn, llm_fn, risk_tier):
    """One agent turn: a parent agent span with tool and model child spans."""
    with tracer.start_as_current_span(f"invoke_agent {agent_name}") as agent:
        agent.set_attribute("gen_ai.operation.name", "invoke_agent")
        agent.set_attribute("gen_ai.agent.name", agent_name)
        agent.set_attribute("governance.risk_tier", risk_tier)
        tool_span = "execute_tool search_policies"
        with tracer.start_as_current_span(tool_span) as tool:
            tool.set_attribute("gen_ai.operation.name", "execute_tool")
            tool.set_attribute("gen_ai.tool.name", "search_policies")
            docs = retrieve_fn(question)
            tool.set_attribute("governance.documents_retrieved", len(docs))
        with tracer.start_as_current_span(f"chat {model}") as llm:
            llm.set_attribute("gen_ai.operation.name", "chat")
            llm.set_attribute("gen_ai.provider.name", provider)
            llm.set_attribute("gen_ai.request.model", model)
            answer, usage = llm_fn(question, docs)
            llm.set_attribute("gen_ai.usage.input_tokens", usage["input"])
            llm.set_attribute("gen_ai.usage.output_tokens", usage["output"])
        return answer


def _retrieve(question):
    return ["fees-policy-2026#3", "fees-policy-2026#4"]


def _llm(question, docs):
    return "The annual platform fee is 0.35 percent.", {"input": 412, "output": 96}


if __name__ == "__main__":
    exporter = InMemorySpanExporter()
    tracer_provider = TracerProvider()
    tracer_provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = tracer_provider.get_tracer("governance.genai")
    traced_agent_turn(tracer, "policy_assistant", "ibm.watsonx.ai",
                      "granite-3-8b-instruct", "What is the platform fee?",
                      _retrieve, _llm, risk_tier="medium")
    spans = sorted(exporter.get_finished_spans(), key=lambda s: s.start_time)
    names = {s.context.span_id: s.name for s in spans}
    for s in spans:
        depth = "  " if s.parent else ""
        attrs = {k: v for k, v in s.attributes.items()
                 if k.startswith(("gen_ai.usage", "gen_ai.tool", "governance."))}
        print(f"{depth}{s.name:<32} parent={names.get(s.parent.span_id) if s.parent else '-'}")
        for k, v in attrs.items():
            print(f"{depth}    {k}={v}")
