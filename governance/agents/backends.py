"""Pluggable LLM backends behind a common interface (Chapter 7)."""

from __future__ import annotations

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
        if "balance" in lower or "loan" in lower:
            return "Based on the knowledge base, your balance is $4,210.00."
        return "I can help with account and loan questions within scope."


def get_governed_llm(backend: LLMBackend) -> GovernedLLM:
    """
    Return a LangChain-compatible chat model or offline stub.

    Production backends require optional packages and credentials; STUB is always available.
    """
    if backend == LLMBackend.STUB:
        return StubLLM()

    if backend == LLMBackend.WATSONX:
        try:
            from langchain_ibm import ChatWatsonx
        except ImportError as exc:
            raise ImportError(
                "Install langchain-ibm and set WX_URL / WX_PROJECT_ID for Watsonx backend."
            ) from exc
        import os

        return ChatWatsonx(
            model_id="ibm/granite-13b-chat-v2",
            url=os.environ.get("WX_URL"),
            project_id=os.environ.get("WX_PROJECT_ID"),
        )

    if backend == LLMBackend.OPENAI:
        try:
            from langchain_openai import ChatOpenAI
        except ImportError as exc:
            raise ImportError("Install langchain-openai for OpenAI backend.") from exc
        return ChatOpenAI(model="gpt-4o", temperature=0.3)

    if backend == LLMBackend.AZURE:
        try:
            from langchain_openai import AzureChatOpenAI
        except ImportError as exc:
            raise ImportError("Install langchain-openai for Azure OpenAI backend.") from exc
        return AzureChatOpenAI(deployment_name="gpt-4o", temperature=0.3)

    if backend == LLMBackend.OLLAMA:
        try:
            from langchain_ollama import ChatOllama
        except ImportError as exc:
            raise ImportError("Install langchain-ollama for Ollama backend.") from exc
        return ChatOllama(model="llama3")

    raise ValueError(f"Unsupported backend: {backend}")
