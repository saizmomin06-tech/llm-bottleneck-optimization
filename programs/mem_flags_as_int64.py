"""Combine several yes/no checks on a large generated array of readings and count the rows passing all of them."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "every yes/no check is stored as a full int64 array (8 bytes per flag) and all six stay alive until the end"}

CHECKS = 6


def make_readings(n, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 1000, size=n, dtype=np.int64)


def pass_count(x):
    flags = []
    for k in range(CHECKS):
        flags.append((x % (k + 3) != 0).astype(np.int64))
    combined = flags[0]
    for f in flags[1:]:
        combined = combined * f
    return int(combined.sum())


def workload(scale):
    x = make_readings(3_000_000 * scale, 13)
    return pass_count(x), int(x[::1000].sum())
