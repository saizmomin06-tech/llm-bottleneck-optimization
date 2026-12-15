"""Process generated batches of readings in memory and wait for a remote acknowledgement after each batch."""
import hashlib
import time

import numpy as np

META = {"label": "mixed", "difficulty": "subtle", "cause": "each batch copies several 30 MB arrays (memory traffic) and then waits for its remote acknowledgement before the next batch starts (waiting on latency)"}


def make_batch(rng):
    return rng.integers(0, 1000, size=3_000_000, dtype=np.int64)


def process(x):
    a = x.copy()
    a += 1
    b = a * 2
    return int(b[::97].sum())


def acknowledge(n, value):
    time.sleep(0.005)  # stands in for network latency
    return hashlib.sha256(("%d:%d" % (n, value)).encode()).hexdigest()[:6]


def workload(scale):
    rng = np.random.default_rng(103)
    acks = []
    for n in range(12 * scale):
        acks.append(acknowledge(n, process(make_batch(rng))))
    return hashlib.sha256("".join(acks).encode()).hexdigest()[:16]
