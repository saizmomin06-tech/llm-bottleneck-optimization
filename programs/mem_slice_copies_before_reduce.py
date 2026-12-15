"""Report the maximum of each of many overlapping windows of a large generated series."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "every window is copied out of the series before its maximum is taken, so the run moves far more data than it reads"}

WIN = 400_000


def make_series(n, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 1_000_000, size=n, dtype=np.int64)


def window_maxima(x, starts):
    out = []
    for s in starts:
        window = x[s:s + WIN].copy()
        out.append(int(window.max()))
    return out


def workload(scale):
    x = make_series(4_000_000, 19)
    starts = list(range(0, 3_500_000, 3_500_000 // (400 * scale)))
    maxima = window_maxima(x, starts)
    return sum(maxima), max(maxima), len(maxima)
