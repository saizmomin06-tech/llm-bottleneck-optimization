"""Look up the exchange rate for each transaction in a generated stream from a remote rate service."""
import hashlib
import random
import time

META = {"label": "io", "difficulty": "obvious", "cause": "the same few currency pairs are requested from the remote service again for every transaction, with no reuse of earlier answers"}

PAIRS = ["P%02d" % i for i in range(30)]


def rate_for(pair):
    time.sleep(0.004)  # stands in for network latency
    return int.from_bytes(hashlib.sha256(pair.encode()).digest()[:3], "big") % 900 + 100


def convert_all(transactions):
    total = 0
    for pair, amount in transactions:
        total += amount * rate_for(pair)
    return total


def workload(scale):
    rnd = random.Random(33)
    transactions = [(rnd.choice(PAIRS), rnd.randrange(1, 500)) for _ in range(150 * scale)]
    return convert_all(transactions)
