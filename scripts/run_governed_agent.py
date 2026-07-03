#!/usr/bin/env python3
"""Run Chapter 7 governed agent pipeline and policy validation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from governance.agents import (  # noqa: E402
    LLMBackend,
    get_governed_llm,
    run_governed_agent,
    validate_run,
)
from governance.agents.multi_agent import MultiAgentGovernor  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Governed agentic AI run (Chapter 7)")
    parser.add_argument("--query", required=True, help="User query to the governed agent")
    parser.add_argument(
        "--backend",
        choices=[b.value for b in LLMBackend],
        default=LLMBackend.STUB.value,
        help="LLM backend (STUB requires no credentials)",
    )
    parser.add_argument("--output-json", default="governed_agent_run.json")
    parser.add_argument(
        "--multi-agent-demo",
        action="store_true",
        help="Also run multi-agent tool policy checks from the chapter",
    )
    args = parser.parse_args()

    llm = get_governed_llm(LLMBackend(args.backend))
    result = run_governed_agent(args.query, llm=llm)
    checks, compliant = validate_run(result)
    payload = {
        "query": args.query,
        "backend": args.backend,
        "response": result.get("response"),
        "governance_flags": result.get("governance_flags", []),
        "audit_log": result.get("audit_log", []),
        "policy_checks": checks,
        "run_compliant": compliant,
    }

    if args.multi_agent_demo:
        gov = MultiAgentGovernor()
        payload["multi_agent_audit"] = []
        for agent, tool in [
            ("researcher", "search_knowledge_base"),
            ("analyst", "calculate"),
            ("writer", "send_email"),
            ("analyst", "search_knowledge_base"),
        ]:
            gov.governed_agent_action(agent, tool)
        payload["multi_agent_audit"] = gov.shared_audit

    Path(args.output_json).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if compliant or "INPUT_BLOCKED" in result.get("governance_flags", []) else 1


if __name__ == "__main__":
    raise SystemExit(main())
