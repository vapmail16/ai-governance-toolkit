"""Argument-level tool policies (Chapter 7, saved in the book as args_gov.py)."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

CORPORA = {'product_library'}
AUTO_LIMIT, HARD_LIMIT = Decimal('250.00'), Decimal('5000.00')
DAILY_LIMIT = Decimal('6000.00')
CURRENCIES = {'GBP', 'EUR', 'USD'}


@dataclass(frozen=True)
class RefundRequest:
    customer_id: str
    order_id: str
    amount: Decimal
    currency: str


def parse_refund(args, orders):
    raw = args.get('amount')
    if not isinstance(raw, (str, int, Decimal)) or isinstance(raw, bool):
        raise ValueError('amount missing or not a decimal string')
    try:
        amount = Decimal(str(raw))
    except InvalidOperation:
        raise ValueError('amount is not a number')
    if not amount.is_finite() or amount <= 0:
        raise ValueError('amount must be positive')
    req = RefundRequest(args.get('customer_id'), args.get('order_id'),
                        amount, args.get('currency'))
    if req.currency not in CURRENCIES:
        raise ValueError(f'currency {req.currency!r} not supported')
    if orders.get(req.order_id) != req.customer_id:
        raise ValueError('order does not belong to customer')
    return req


def govern_arguments(tool, args, orders=None, refunded_today=None):
    if tool == 'retrieve_doc':
        if args.get('corpus') not in CORPORA:
            return 'BLOCK', f"corpus '{args.get('corpus')}' outside scope"
        return 'ALLOW', 'corpus in scope'
    if tool != 'issue_refund':
        return 'BLOCK', 'tool has no argument policy'
    try:
        req = parse_refund(args, orders or {})
    except ValueError as err:
        return 'BLOCK', str(err)
    spent = (refunded_today or {}).get(req.customer_id, Decimal('0'))
    if req.amount > HARD_LIMIT:
        return 'BLOCK', f'amount {req.amount} above hard limit'
    if spent + req.amount > DAILY_LIMIT:
        return 'BLOCK', f'daily total {spent + req.amount} above limit'
    if req.amount <= AUTO_LIMIT:
        return 'ALLOW', f'amount {req.amount} within autonomous limit'
    return 'ESCALATE', f'amount {req.amount} needs human approval'


ORDERS = {'ord-77': 'cust-1042', 'ord-91': 'cust-2077'}
REFUNDED_TODAY = {'cust-2077': Decimal('5200.00')}


def _refund(amount, order='ord-77', cust='cust-1042', cur='GBP'):
    args = {'customer_id': cust, 'order_id': order, 'currency': cur}
    if amount is not None:
        args['amount'] = amount
    return ('issue_refund', args)


EXAMPLE_CALLS = [
    ('retrieve_doc', {'corpus': 'product_library'}),
    ('retrieve_doc', {'corpus': 'compliance_memos'}),
    _refund('120.00'),
    _refund('1800.00'),
    _refund('9400.00'),
    _refund(None),
    _refund('-50.00'),
    _refund('80.00', order='ord-91'),
    _refund('900.00', order='ord-91', cust='cust-2077'),
]

if __name__ == "__main__":
    for tool, args in EXAMPLE_CALLS:
        verdict, reason = govern_arguments(tool, args, ORDERS, REFUNDED_TODAY)
        print(f"[{verdict:<8}] {tool:<13} {reason}")
