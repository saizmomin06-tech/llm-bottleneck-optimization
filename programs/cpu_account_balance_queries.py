"""Answer as-of-date balance queries against a seeded ledger of deposits and withdrawals in cents."""
import random

META = {"label": "cpu", "difficulty": "obvious", "cause": "every balance query re-adds the whole ledger instead of sorting once and using running totals with a binary search"}


def make_ledger(count, days, seed):
    rng = random.Random(seed)
    ledger = []
    for _ in range(count):
        day = rng.randrange(days)
        cents = rng.randrange(-40000, 60000)
        ledger.append((day, cents))
    return ledger


def lowest_running_balance(ledger):
    ordered = sorted(ledger)
    total = 0
    lowest = 0
    for _, cents in ordered:
        total += cents
        lowest = min(lowest, total)
    return lowest


def balance_as_of(ledger, day):
    total = 0
    for entry_day, cents in ledger:
        if entry_day <= day:
            total += cents
    return total


def workload(scale):
    ledger = make_ledger(4000, 730, 31)
    rng = random.Random(32)
    digest = 0
    negative = 0
    for _ in range(1200 * scale):
        day = rng.randrange(-5, 735)
        balance = balance_as_of(ledger, day)
        if balance < 0:
            negative += 1
        digest = (digest * 131 + balance) % 1000000007
    return (digest, negative, lowest_running_balance(ledger))
