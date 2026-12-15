"""A long NumPy expression that creates many full-size temporary arrays."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "temporary arrays from a chained expression; looks like compute but is bandwidth-bound"}


def workload(scale):
    rng = np.random.default_rng(0)
    n = 4_000_000
    x = rng.random(n)
    y = rng.random(n)
    acc = 0.0
    for _ in range(4 * scale):
        r = x * y + x * 2.0 + y * 3.0 + x * y * y - x * x
        acc += float(r[0])
    return round(acc, 6)
