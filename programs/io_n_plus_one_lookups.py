"""Resolve display names for a generated list of order lines from a remote catalog service."""
import hashlib
import time

META = {"label": "io", "difficulty": "subtle", "cause": "one remote call is made per order line although the service also offers a batch call, so run time is dominated by waiting on round trips"}


def name_for(key):
    return hashlib.sha256(("item-%d" % key).encode()).hexdigest()[:10]


class Catalog:
    def fetch_one(self, key):
        time.sleep(0.004)  # stands in for network latency
        return name_for(key)

    def fetch_many(self, keys):
        time.sleep(0.004 + 0.00005 * len(keys))
        return {k: name_for(k) for k in keys}


def resolve(lines, catalog):
    return [catalog.fetch_one(k) for k in lines]


def workload(scale):
    lines = [(i * 37 + i // 5) % 500 for i in range(120 * scale)]
    names = resolve(lines, Catalog())
    return hashlib.sha256("|".join(names).encode()).hexdigest()[:16]
