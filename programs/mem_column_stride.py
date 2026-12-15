"""Sum a row-major matrix column by column, so every step jumps across memory."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "strided column access on a row-major array; cache-miss bound with a small footprint"}


def workload(scale):
    n = 3000
    a = np.ones((n, n))
    total = 0.0
    for _ in range(20 * scale):
        for j in range(n):
            total += float(a[:, j].sum())
    return total
