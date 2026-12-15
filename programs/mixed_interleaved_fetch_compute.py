"""For each generated item, fetch a seed from a remote service and then run a long deterministic mixing loop on it."""
import hashlib
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "each item waits for its remote fetch and then burns CPU on mixing, one item at a time, so neither the waiting nor the computing overlaps"}


def fetch_seed(item):
    time.sleep(0.01)  # stands in for network latency
    return int.from_bytes(hashlib.sha256(("seed%d" % item).encode()).digest()[:4], "big")


def mix(seed):
    x = seed
    for _ in range(40_000):
        x = (x * 1103515245 + 12345) % 2147483648
    return x


def workload(scale):
    total = 0
    for item in range(25 * scale):
        total = (total + mix(fetch_seed(item))) % 1_000_000_007
    return total
