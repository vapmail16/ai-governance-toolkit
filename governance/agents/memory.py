"""Governed agent memory (Chapter 7, saved in the book as memory.py)."""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

RETENTION = {'session_note': timedelta(days=1),
             'customer_preference': timedelta(days=90)}
EMAIL = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'


@dataclass(frozen=True)
class Principal:
    # Built from a verified session token, never from model output.
    user_id: str
    tenant_id: str
    roles: frozenset = frozenset()


class GovernedMemory:
    def __init__(self):
        self.partitions = {}   # one store per tenant
        self.access_log = []

    def _allowed(self, who, owner):
        return who.user_id == owner or 'advisor' in who.roles

    def _log(self, who, action, owner, outcome, now):
        self.access_log.append((now.isoformat(), who.tenant_id,
                                who.user_id, action, owner, outcome))

    def write(self, who, owner, kind, text, now):
        if not self._allowed(who, owner):
            outcome = 'DENIED: caller may not write this record'
        elif kind not in RETENTION:
            outcome = 'REJECTED: no retention rule for this kind'
        else:
            store = self.partitions.setdefault(who.tenant_id, [])
            store.append({'owner': owner, 'kind': kind,
                          'text': re.sub(EMAIL, '[REDACTED_EMAIL]', text),
                          'expires': now + RETENTION[kind]})
            outcome = 'STORED'
        self._log(who, 'write', owner, outcome, now)
        return outcome

    def read(self, who, owner, now):
        if not self._allowed(who, owner):
            self._log(who, 'read', owner, 'DENIED', now)
            return []
        store = self.partitions.get(who.tenant_id, [])
        found = [i['text'] for i in store
                 if i['owner'] == owner and i['expires'] > now]
        self._log(who, 'read', owner, f'{len(found)} record(s)', now)
        return found


if __name__ == "__main__":
    day0 = datetime(2026, 3, 2, 9, 0)
    cust = Principal('cust_1042', 'bank_uk')
    other = Principal('cust_2077', 'bank_uk')
    advisor_uk = Principal('adv_07', 'bank_uk', frozenset({'advisor'}))
    advisor_ie = Principal('adv_31', 'bank_ie', frozenset({'advisor'}))
    mem = GovernedMemory()
    print(mem.write(cust, 'cust_1042', 'customer_preference',
                    'Statements by post', day0))
    print(mem.write(cust, 'cust_1042', 'session_note',
                    'Fees; mail jo@example.com', day0))
    print(mem.write(cust, 'cust_1042', 'marketing_profile',
                    'Likely to buy premium tier', day0))
    print(mem.write(other, 'cust_1042', 'session_note', 'note', day0))
    later = day0 + timedelta(days=2)
    for label, who, when in [('owner, day 0', cust, day0),
                             ('other customer', other, day0),
                             ('advisor, same bank', advisor_uk, day0),
                             ('advisor, other bank', advisor_ie, day0),
                             ('owner, day 2', cust, later)]:
        print(f"{label:<20}: {mem.read(who, 'cust_1042', when)}")
    print(f"{'access log entries':<20}: {len(mem.access_log)}")
