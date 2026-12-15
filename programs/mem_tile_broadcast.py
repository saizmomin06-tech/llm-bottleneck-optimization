"""Apply several sets of per-feature weights to a large generated table of integer measurements."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "the weight vector is tiled into a table as large as the data before multiplying, so each pass builds and reads extra full-size arrays"}

FEATURES = 64


def make_table(n, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 100, size=(n, FEATURES), dtype=np.int64)


def weighted_rows(x, w):
    tiled = np.tile(w, (x.shape[0], 1))
    return (x * tiled).sum(axis=1)


def workload(scale):
    x = make_table(100_000 * scale, 7)
    total = 0
    for k in range(4):
        w = (np.arange(FEATURES, dtype=np.int64) + k) % 5
        total += int(weighted_rows(x, w).sum())
    return total
