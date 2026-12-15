"""Fetch the order total of each generated customer from a remote service, then rank the customers by total."""
import hashlib
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "one remote call per customer (waiting on latency) and a rank computed by comparing each customer with every other one (CPU)"}


def fetch_total(customer):
    time.sleep(0.005)  # stands in for network latency
    return int.from_bytes(hashlib.sha256(("c%d" % customer).encode()).digest()[:3], "big") % 100_000


def rank_all(totals):
    ranks = []
    for a in totals:
        higher = 0
        for b in totals:
            if b > a:
                higher += 1
        ranks.append(higher + 1)
    return ranks


def workload(scale):
    totals = [fetch_total(c) for c in range(40 * scale)]
    totals = totals * 73
    ranks = rank_all(totals)
    return sum(ranks), min(ranks), len(ranks)
