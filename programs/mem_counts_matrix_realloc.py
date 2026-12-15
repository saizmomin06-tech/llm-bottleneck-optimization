"""Build a joint count table of two generated category columns for several batches and report totals."""
import numpy as np

META = {"label": "memory", "difficulty": "obvious", "cause": "a new 4000 by 4000 table of zeros (128 MB) is allocated and cleared for every batch instead of reusing one"}

SIDE = 4000


def make_batch(rng, n):
    return rng.integers(0, SIDE, size=n), rng.integers(0, SIDE, size=n)


def batch_counts(a, b):
    table = np.zeros((SIDE, SIDE), dtype=np.int64)
    np.add.at(table, (a[:2000], b[:2000]), 1)
    table[a[2000:], b[2000:]] += 1
    return int(table.max()), int(table.sum()), int(table[a[0], b[0]])


def workload(scale):
    rng = np.random.default_rng(41)
    results = [batch_counts(*make_batch(rng, 40_000)) for _ in range(10 * scale)]
    return sum(r[0] for r in results), sum(r[1] for r in results), sum(r[2] for r in results)
