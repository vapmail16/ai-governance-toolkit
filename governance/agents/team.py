"""Multi-agent governance with verified identities (Chapter 7, team.py)."""

import hashlib
import hmac

SIGNING_KEY = b'rotate-me'   # held by the platform, never by an agent
ROLE_TOOLS = {'researcher': {'search_knowledge_base', 'retrieve_doc'},
              'analyst': {'calculate', 'retrieve_doc'},
              'writer': set()}
AGENTS = {'agent-r1': 'researcher', 'agent-a1': 'analyst',
          'agent-w1': 'writer'}


def issue_token(agent_id):
    return hmac.new(SIGNING_KEY, agent_id.encode(),
                    hashlib.sha256).hexdigest()


def verified(agent_id, token):
    return (agent_id in AGENTS
            and hmac.compare_digest(token, issue_token(agent_id)))


shared_audit = []


def governed_agent_action(agent_id, token, tool, on_behalf_of=None):
    if not verified(agent_id, token):
        decision = 'BLOCK'
    else:
        allowed = ROLE_TOOLS[AGENTS[agent_id]]
        if on_behalf_of is not None:
            # Delegation never adds privilege: the delegate keeps
            # only the tools that the delegating agent also holds.
            allowed = allowed & ROLE_TOOLS.get(AGENTS.get(on_behalf_of), set())
        decision = 'ALLOW' if tool in allowed else 'BLOCK'
    shared_audit.append((agent_id, on_behalf_of, tool, decision))
    return decision


if __name__ == "__main__":
    t = {a: issue_token(a) for a in AGENTS}
    requests = [
        ('agent-r1', t['agent-r1'], 'search_knowledge_base', None),
        ('agent-a1', t['agent-a1'], 'calculate', None),
        ('agent-w1', t['agent-w1'], 'send_email', None),
        ('agent-a1', t['agent-a1'], 'search_knowledge_base', None),
        ('agent-r1', t['agent-r1'], 'search_knowledge_base', 'agent-w1'),
        ('agent-r1', 'forged-token', 'search_knowledge_base', None),
    ]
    for agent, token, tool, via in requests:
        d = governed_agent_action(agent, token, tool, via)
        who = f"{agent} for {via}" if via else agent
        if not verified(agent, token):
            who += ' (bad token)'
        print(f"[{d}]  {who:<22} requests {tool}")
    print(f"audit entries: {len(shared_audit)}")
