"""Compute running window sums over a long series of generated readings."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "all overlapping windows are materialised as one large 2D array before summing, so memory use is the window length times the series length"}

WINDOW = 64


def make_series(n, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 100, size=n, dtype=np.int64)


def window_sums(x, w):
    windows = np.stack([x[i:i + w] for i in range(len(x) - w + 1)])
    return windows.sum(axis=1)


def workload(scale):
    x = make_series(120_000 * scale, 8)
    sums = window_sums(x, WINDOW)
    return int(sums.max()), int(sums.min()), int(sums[::101].sum())
