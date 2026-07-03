"""Multi-agent governance with shared audit log (Chapter 7)."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from governance.agents.policy import DEFAULT_AGENT_POLICY, load_agent_policy


class MultiAgentGovernor:
    """Mediate per-role tool requests and record to one shared audit log."""

    def __init__(
        self,
        agent_policy: Optional[Dict[str, List[str]]] = None,
        *,
        config_path: Optional[Path] = None,
    ) -> None:
        if agent_policy is not None:
            self.agent_policy = agent_policy
        elif config_path is not None:
            self.agent_policy = load_agent_policy(config_path)
        else:
            self.agent_policy = load_agent_policy()
        self.shared_audit: List[str] = []

    def governed_agent_action(self, agent: str, tool: str) -> bool:
        allowed_tools = self.agent_policy.get(agent, [])
        allowed = tool in allowed_tools
        self.shared_audit.append(f"{agent} -> {tool}: {'ALLOW' if allowed else 'BLOCK'}")
        return allowed

    def reset_audit(self) -> None:
        self.shared_audit.clear()
