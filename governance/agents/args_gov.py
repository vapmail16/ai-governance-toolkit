"""Argument-level tool policies (Chapter 7, saved in the book as args_gov.py)."""

TOOL_POLICIES = {
    'retrieve_doc': {'corpus': {'product_library'}},
    'issue_refund': {'auto_limit': 250.00, 'escalate_limit': 5000.00},
}


def govern_arguments(tool, args):
    policy = TOOL_POLICIES.get(tool)
    if policy is None:
        return 'BLOCK', 'tool has no argument policy'
    if tool == 'retrieve_doc':
        if args.get('corpus') not in policy['corpus']:
            return 'BLOCK', f"corpus '{args.get('corpus')}' outside scope"
        return 'ALLOW', 'corpus in scope'
    if tool == 'issue_refund':
        amount = args.get('amount', 0)
        if amount <= policy['auto_limit']:
            return 'ALLOW', f'amount {amount:.2f} within autonomous limit'
        if amount <= policy['escalate_limit']:
            return 'ESCALATE', f'amount {amount:.2f} needs human approval'
        return 'BLOCK', f'amount {amount:.2f} above hard limit'
    return 'BLOCK', 'tool has no argument policy'


EXAMPLE_CALLS = [
    ('retrieve_doc', {'corpus': 'product_library'}),
    ('retrieve_doc', {'corpus': 'compliance_memos'}),
    ('issue_refund', {'amount': 120.00}),
    ('issue_refund', {'amount': 1800.00}),
    ('issue_refund', {'amount': 9400.00}),
]

if __name__ == "__main__":
    for tool, args in EXAMPLE_CALLS:
        verdict, reason = govern_arguments(tool, args)
        print(f"[{verdict:<8}] {tool:<13} {reason}")
