"""Gather values through a random permutation: every access misses the cache."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "random access pattern; cache-miss/latency bound rather than compute bound"}


def workload(scale):
    rng = np.random.default_rng(0)
    n = 6_000_000
    data = np.arange(n, dtype=np.int64)
    perm = rng.permutation(n)
    total = 0
    for _ in range(4 * scale):
        total += int(data[perm].sum())
    return total
