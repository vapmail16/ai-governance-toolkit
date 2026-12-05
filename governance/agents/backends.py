"""Pluggable LLM backends behind a common interface (Chapter 7)."""

from __future__ import annotations

import os
from enum import Enum
from typing import Any, Protocol


class LLMBackend(str, Enum):
    WATSONX = "watsonx"
    OPENAI = "openai"
    AZURE = "azure_openai"
    OLLAMA = "ollama"
    STUB = "stub"


class GovernedLLM(Protocol):
    def invoke(self, prompt: str) -> str: ...


class StubLLM:
    """Offline backend for tests and demos — no external API calls."""

    def invoke(self, prompt: str) -> str:
        lower = prompt.lower()
        if "issued" in lower:
            return "Your refund has been issued and will arrive in 3 days."
        if "balance" in lower or "loan" in lower:
            return "Based on the knowledge base, your balance is $4,210.00."
        return "I can help with account and loan questions within scope."


# Model IDs change often. Read them from configuration and check each
# provider's model lifecycle page before deployment.
MODELS = {
    LLMBackend.WATSONX: os.getenv("WX_MODEL_ID", "ibm/granite-4-h-small"),
    LLMBackend.OPENAI: os.getenv("OPENAI_MODEL", "gpt-5.5"),
    LLMBackend.OLLAMA: os.getenv("OLLAMA_MODEL", "granite4"),
}
REQUIRED_ENV = {
    LLMBackend.WATSONX: ["WATSONX_APIKEY", "WATSONX_URL", "WATSONX_PROJECT_ID"],
    LLMBackend.OPENAI: ["OPENAI_API_KEY"],
    LLMBackend.AZURE: ["AZURE_OPENAI_API_KEY", "AZURE_OPENAI_ENDPOINT",
                       "AZURE_OPENAI_DEPLOYMENT", "OPENAI_API_VERSION"],
    LLMBackend.OLLAMA: [],
}


def get_governed_llm(backend) -> GovernedLLM:
    """Return a configured chat model, or fail loudly.

    Unknown backend names raise ValueError, and missing credentials raise
    RuntimeError naming the variables to set, so a misconfiguration never
    returns None. STUB is the offline backend used by tests.
    """
    backend = LLMBackend(backend)
    if backend == LLMBackend.STUB:
        return StubLLM()
    missing = [v for v in REQUIRED_ENV[backend] if not os.getenv(v)]
    if missing:
        raise RuntimeError(f"{backend.value}: set {', '.join(missing)}")
    if backend == LLMBackend.WATSONX:
        from langchain_ibm import ChatWatsonx
        return ChatWatsonx(model_id=MODELS[backend],
                           url=os.environ["WATSONX_URL"],
                           project_id=os.environ["WATSONX_PROJECT_ID"])
    if backend == LLMBackend.OPENAI:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=MODELS[backend])
    if backend == LLMBackend.AZURE:
        from langchain_openai import AzureChatOpenAI
        return AzureChatOpenAI(
            azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT"])
    if backend == LLMBackend.OLLAMA:
        from langchain_ollama import ChatOllama
        return ChatOllama(model=MODELS[backend])
    raise ValueError(f"unsupported backend: {backend.value}")


if __name__ == "__main__":
    for name in ("watsonx", "azure_openai", "gemini"):
        try:
            get_governed_llm(name)
        except (ValueError, RuntimeError) as err:
            print(f"{name:<13}-> {type(err).__name__}: {err}")
