"""CPU-heavy prime search while a large, mostly unused array stays resident."""
import math

import numpy as np

META = {"label": "cpu", "difficulty": "subtle", "cause": "pure-Python prime search; the large resident array is not the bottleneck"}


def is_prime(n):
    if n < 2:
        return False
    for d in range(2, math.isqrt(n) + 1):
        if n % d == 0:
            return False
    return True


def workload(scale):
    ballast = np.ones(30_000_000)
    count = sum(1 for n in range(200000 * scale) if is_prime(n))
    return count + int(ballast[::1000].sum())
