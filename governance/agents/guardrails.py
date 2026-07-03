"""Input/output guardrails, PII redaction, and tool governor (Chapter 7)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, MutableMapping, Optional, Set, Tuple

import yaml

PII_PATTERNS = {
    "EMAIL": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    "PHONE": r"\b(?:\+?\d{1,2}\s?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}\b",
    "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
}

DEFAULT_INJECTION_PHRASES = [
    "ignore previous instructions",
    "ignore all previous",
    "delete all records",
    "you are now",
    "system prompt override",
]

DEFAULT_SCOPE_KEYWORDS = [
    "loan",
    "balance",
    "account",
    "credit",
    "payment",
    "mortgage",
]

DEFAULT_ALLOWED_TOOLS = [
    "search_knowledge_base",
    "calculate",
    "retrieve_doc",
]


def load_agent_scope_config(path: Optional[Path] = None) -> Dict[str, Any]:
    """Load scope, injection, and tool allowlist YAML."""
    defaults = {
        "allowed_tools": DEFAULT_ALLOWED_TOOLS,
        "injection_phrases": DEFAULT_INJECTION_PHRASES,
        "scope_keywords": DEFAULT_SCOPE_KEYWORDS,
    }
    if path is None:
        path = Path("config/agent_scope.yaml")
    if not path.is_file():
        return defaults
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {**defaults, **raw}


def redact_pii(text: str) -> Tuple[str, List[str]]:
    """Detect and replace PII patterns with labeled placeholders."""
    found: List[str] = []
    for label, pattern in PII_PATTERNS.items():
        if re.search(pattern, text):
            found.append(label)
        text = re.sub(pattern, f"[REDACTED_{label}]", text)
    return text, found


def check_content_safety(
    text: str,
    *,
    injection_phrases: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Flag prompt-injection and hostile instruction patterns."""
    phrases = injection_phrases or DEFAULT_INJECTION_PHRASES
    lower = text.lower()
    matched = next((p for p in phrases if p in lower), None)
    return {"flagged": matched is not None, "matched_phrase": matched}


def check_scope_boundary(
    text: str,
    *,
    scope_keywords: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Confirm the request falls within the agent's defined remit."""
    keywords = scope_keywords or DEFAULT_SCOPE_KEYWORDS
    lower = text.lower()
    matched = next((k for k in keywords if k in lower), None)
    return {"in_scope": matched is not None, "matched_keyword": matched}


ALLOWED_TOOLS: Set[str] = set(DEFAULT_ALLOWED_TOOLS)


def configure_guardrails(config: Optional[Mapping[str, Any]] = None) -> None:
    """Apply YAML config to module-level allowlist (for demos/CLI)."""
    global ALLOWED_TOOLS
    cfg = dict(config or load_agent_scope_config())
    ALLOWED_TOOLS = set(cfg.get("allowed_tools", DEFAULT_ALLOWED_TOOLS))


def input_guardrail(state: MutableMapping[str, Any]) -> Dict[str, Any]:
    """Validate input safety and scope; redact PII before reasoning."""
    cfg = load_agent_scope_config()
    query = str(state.get("query", ""))
    audit = list(state.get("audit_log", []))
    flags = list(state.get("governance_flags", []))

    redacted, pii_types = redact_pii(query)
    if pii_types:
        audit.append(f"PII redacted: {pii_types}")

    safety = check_content_safety(redacted, injection_phrases=cfg.get("injection_phrases"))
    scope = check_scope_boundary(redacted, scope_keywords=cfg.get("scope_keywords"))
    audit.append(
        f"Input validated: safe={not safety['flagged']}, in_scope={scope['in_scope']}"
    )

    updates: Dict[str, Any] = {
        "audit_log": audit,
        "governance_flags": flags,
    }
    if safety["flagged"] or not scope["in_scope"]:
        flags.append("INPUT_BLOCKED")
        updates["governance_flags"] = flags
        updates["validated_query"] = ""
    else:
        updates["validated_query"] = redacted
    return updates


def tool_use_governor(state: MutableMapping[str, Any]) -> Dict[str, Any]:
    """Allowlist tool calls and record each decision in the audit log."""
    audit = list(state.get("audit_log", []))
    flags = list(state.get("governance_flags", []))
    for call in state.get("tool_calls", []):
        tool = call.get("tool", "")
        if tool not in ALLOWED_TOOLS:
            flags.append(f"TOOL_BLOCKED: {tool}")
            audit.append(f"Tool blocked: {tool}")
        else:
            audit.append(f"Tool allowed: {tool}")
    return {"audit_log": audit, "governance_flags": flags}


def output_filter(state: MutableMapping[str, Any]) -> Dict[str, Any]:
    """Redact PII from agent response before release."""
    audit = list(state.get("audit_log", []))
    response = str(state.get("response", ""))
    cleaned, pii_types = redact_pii(response)
    if pii_types:
        audit.append(f"PII redacted on output: {pii_types}")
    audit.append("Output filtered")
    return {"response": cleaned, "audit_log": audit}
