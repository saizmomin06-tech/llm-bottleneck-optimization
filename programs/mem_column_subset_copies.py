"""Report the total of selected columns of a large generated table for many different column selections."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "each selection builds a new table with a copy of the chosen columns before summing, so the run is dominated by copying data"}

COLS = 400


def make_table(rows, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 1000, size=(rows, COLS), dtype=np.int32)


def selection_total(table, cols):
    chosen = table[:, cols]
    return int(chosen.sum())


def workload(scale):
    table = make_table(20_000, 43)
    rng = np.random.default_rng(44)
    total = 0
    for _ in range(15 * scale):
        cols = np.sort(rng.choice(COLS, size=200, replace=False))
        total += selection_total(table, cols)
    return total
