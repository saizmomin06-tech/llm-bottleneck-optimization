"""Apply a series of calibration factors to a large block of integer readings and total the rounded results."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "every call converts the whole block to a new float64 array and allocates two more temporaries, so each pass is dominated by allocating and filling large arrays"}


def load_values(n, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 5000, size=n, dtype=np.int32)


def calibrated_total(values, factor):
    as_float = values.astype(np.float64)
    as_float *= factor
    shifted = as_float + 0.5
    return float(np.floor(shifted).sum())


def workload(scale):
    values = load_values(5_000_000, 23)
    total = 0.0
    for k in range(10 * scale):
        total += calibrated_total(values, 1.0 + k * 0.125)
    return round(total, 3)
