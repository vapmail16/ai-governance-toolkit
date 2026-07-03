"""Tests for Chapter 7 LLM backend registry (offline stubs)."""

from governance.agents.backends import LLMBackend, StubLLM, get_governed_llm


def test_stub_llm_backend():
    llm = StubLLM()
    out = llm.invoke("What is my loan balance?")
    assert "balance" in out.lower()


def test_get_governed_llm_returns_stub_by_default():
    llm = get_governed_llm(LLMBackend.STUB)
    assert llm.invoke("hello")


def test_llm_backend_enum_values():
    assert LLMBackend.WATSONX.value == "watsonx"
    assert LLMBackend.OPENAI.value == "openai"
