"""Autonomy levels, run validation, and multi-agent policy helpers (Chapter 7)."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Mapping, MutableMapping, Optional, Tuple

import yaml


class AutonomyLevel(str, Enum):
    ASSISTED = "assisted"
    SUPERVISED = "supervised"
    CONDITIONAL = "conditional"
    AUTONOMOUS = "autonomous"


DEFAULT_AGENT_POLICY: Dict[str, List[str]] = {
    "researcher": ["search_knowledge_base", "retrieve_doc"],
    "analyst": ["calculate", "retrieve_doc"],
    "writer": [],
}


def load_agent_policy(path: Optional[Path] = None) -> Dict[str, List[str]]:
    if path is None:
        path = Path("config/agent_policy.yaml")
    if not path.is_file():
        return dict(DEFAULT_AGENT_POLICY)
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return dict(raw.get("agent_policy", DEFAULT_AGENT_POLICY))


def governance_intensity(level: AutonomyLevel) -> str:
    """Map autonomy level to expected governance intensity."""
    return {
        AutonomyLevel.ASSISTED: "human approves each action",
        AutonomyLevel.SUPERVISED: "human reviews samples",
        AutonomyLevel.CONDITIONAL: "human on escalation triggers",
        AutonomyLevel.AUTONOMOUS: "automated guardrails only",
    }[level]


def validate_run(state: Mapping[str, Any]) -> Tuple[Dict[str, bool], bool]:
    """Assert a completed agent run satisfies governance policy."""
    audit_log = list(state.get("audit_log", []))
    flags = list(state.get("governance_flags", []))
    checks = {
        "input_was_validated": any("Input validated" in e for e in audit_log),
        "no_unauthorized_tool": not any(
            str(f).startswith("TOOL_BLOCKED") for f in flags
        ),
        "output_was_filtered": any("Output filtered" in e for e in audit_log),
        "audit_log_present": len(audit_log) > 0,
    }
    return checks, all(checks.values())


def governed_agent_action(
    agent: str,
    tool: str,
    agent_policy: Mapping[str, List[str]],
    shared_audit: MutableMapping[str, Any],
) -> bool:
    """Check one agent-tool request against per-role policy and append to shared audit."""
    allowed_tools = agent_policy.get(agent, [])
    allowed = tool in allowed_tools
    log = shared_audit.setdefault("entries", [])
    log.append(f"{agent} -> {tool}: {'ALLOW' if allowed else 'BLOCK'}")
    return allowed
