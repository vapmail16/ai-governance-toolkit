"""Structured execution events and run validation (Chapter 7, events.py)."""

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Optional

POLICY_VERSION = 'agent-policy-2026.03'
RUNS_ALLOWED = {'ALLOW', 'APPROVED'}


@dataclass(frozen=True)
class ExecutionEvent:
    agent_id: str
    action: str             # e.g. 'input_check', 'tool:issue_refund'
    decision: str           # ALLOW, BLOCK, ESCALATE, APPROVED, ...
    executed: bool          # did the action actually run?
    timestamp: str
    policy_version: str = POLICY_VERSION
    reviewer: Optional[str] = None


def record(agent_id, action, decision, executed, reviewer=None,
           now=None):
    now = now or datetime.now(timezone.utc)
    return asdict(ExecutionEvent(agent_id, action, decision, executed,
                                 now.isoformat(), reviewer=reviewer))


def validate_run(events):
    tools = [e for e in events if e['action'].startswith('tool:')]
    ran = [e for e in tools if e['executed']]
    checks = {
        'input_was_checked':
            any(e['action'] == 'input_check' for e in events),
        'only_permitted_calls_ran':
            all(e['decision'] in RUNS_ALLOWED for e in ran),
        'approvals_name_a_reviewer':
            all(e['reviewer'] for e in ran if e['decision'] == 'APPROVED'),
        'output_was_filtered':
            any(e['action'] == 'output_filter' and e['executed']
                for e in events),
        'policy_version_current':
            all(e['policy_version'] == POLICY_VERSION for e in events),
    }
    return checks, all(checks.values())


if __name__ == "__main__":
    from governance.agents.loop import (build_governed_loop, resume_run,
                                        start_run)
    app = build_governed_loop()
    start_run(app, "Please refund my account for order 77", "v1")
    result = resume_run(app, "v1", "tok-ana", True)
    events = result["events"]
    for e in events:
        print(f"{e['action']:<28} {e['decision']:<9} "
              f"executed={str(e['executed']):<5} reviewer={e['reviewer']}")
    checks, ok = validate_run(events)
    for name, passed in checks.items():
        print(f"[{'PASS' if passed else 'FAIL'}]  {name}")
    print(f"run compliant: {ok}")
    # Tamper: a blocked call that still ran must fail validation.
    bad = events + [record('refund_agent', 'tool:send_email', 'BLOCK', True)]
    print(f"tampered run compliant: {validate_run(bad)[1]}")
