"""Run several update passes over a grid of readings and total every column after each pass."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "sums columns of a row-major array one at a time, so every access strides across memory"}


def make_grid(n, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 100, size=(n, n), dtype=np.int64)


def column_total(grid):
    total = 0
    for j in range(grid.shape[1]):
        total += int(grid[:, j].sum())
    return total


def workload(scale):
    grid = make_grid(2500, 8)
    result = 0
    for step in range(4 * scale):
        grid = (grid * 3 + step) & 127
        result += column_total(grid)
    return result
