"""Copy a large array on every loop iteration instead of updating it in place."""
import numpy as np

META = {"label": "memory", "difficulty": "obvious", "cause": "needless full-array copies; limited by memory bandwidth"}


def workload(scale):
    a = np.ones(8_000_000)
    for _ in range(15 * scale):
        b = a.copy()
        b += 1.0
        a = b
    return float(a[0])
