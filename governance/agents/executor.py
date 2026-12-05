"""Tool governor with an execution boundary (Chapter 7, executor.py)."""

ALLOWED_TOOLS = {'search_knowledge_base', 'calculate', 'retrieve_doc'}


def tool_use_governor(state):
    approved = []
    for call in state['tool_calls']:
        if call['tool'] in ALLOWED_TOOLS:
            approved.append(call)
            state['audit_log'].append(f"Tool allowed: {call['tool']}")
        else:
            state['governance_flags'].append(
                f"TOOL_BLOCKED: {call['tool']}")
            state['audit_log'].append(f"Tool blocked: {call['tool']}")
    state['approved_calls'] = approved
    return state


def execute_tools(state, registry):
    # The executor reads approved calls only, never the raw plan.
    state['tool_results'] = [
        registry[call['tool']](**call['args'])
        for call in state['approved_calls']]
    return state


if __name__ == "__main__":
    ran = []

    def tool(name):
        def run(**args):
            ran.append(name)
            return f'{name} done'
        return run

    registry = {n: tool(n) for n in ('search_knowledge_base', 'calculate',
                                     'send_email', 'delete_record')}
    state = {'tool_calls': [{'tool': n, 'args': {}} for n in registry],
             'audit_log': [], 'governance_flags': []}
    execute_tools(tool_use_governor(state), registry)
    for e in state['audit_log']:
        verdict = 'ALLOW' if e.startswith('Tool allowed') else 'BLOCK'
        print(f"[{verdict}]  {e.split(': ')[1]}")
    print(f"executed: {ran}")
