"""Tests for Chapter 7 multi-agent governance."""

from governance.agents.multi_agent import MultiAgentGovernor
from governance.agents.policy import DEFAULT_AGENT_POLICY


def test_multi_agent_governor_chapter_examples():
    gov = MultiAgentGovernor(DEFAULT_AGENT_POLICY)
    assert gov.governed_agent_action("researcher", "search_knowledge_base") is True
    assert gov.governed_agent_action("analyst", "calculate") is True
    assert gov.governed_agent_action("writer", "send_email") is False
    assert gov.governed_agent_action("analyst", "search_knowledge_base") is False
    assert len(gov.shared_audit) == 4
    assert "researcher -> search_knowledge_base: ALLOW" in gov.shared_audit[0]


def test_shared_audit_records_blocks():
    gov = MultiAgentGovernor({"writer": []})
    gov.governed_agent_action("writer", "send_email")
    assert gov.shared_audit[-1] == "writer -> send_email: BLOCK"
