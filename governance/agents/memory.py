"""Governed agent memory with retention and redaction (Chapter 7, saved in the book as memory.py)."""

import re
from datetime import datetime, timedelta

RETENTION = {'session_note': timedelta(days=1),
             'customer_preference': timedelta(days=90)}
EMAIL = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'


class GovernedMemory:
    def __init__(self):
        self.items = []

    def write(self, owner, kind, text, now):
        if kind not in RETENTION:
            return 'REJECTED: no retention rule for this kind'
        clean = re.sub(EMAIL, '[REDACTED_EMAIL]', text)
        self.items.append({'owner': owner, 'kind': kind, 'text': clean,
                           'expires': now + RETENTION[kind]})
        return 'STORED'

    def read(self, owner, now):
        return [i['text'] for i in self.items
                if i['owner'] == owner and i['expires'] > now]


if __name__ == "__main__":
    day0 = datetime(2026, 3, 2, 9, 0)
    mem = GovernedMemory()
    print(mem.write('cust_1042', 'customer_preference', 'Prefers statements by post', day0))
    print(mem.write('cust_1042', 'session_note',
                    'Asked about fees; contact jane.roe@example.com', day0))
    print(mem.write('cust_1042', 'marketing_profile', 'Likely to buy premium tier', day0))
    print(f"same customer, day 0 : {mem.read('cust_1042', day0)}")
    print(f"other customer, day 0: {mem.read('cust_2077', day0)}")
    print(f"same customer, day 2 : {mem.read('cust_1042', day0 + timedelta(days=2))}")
