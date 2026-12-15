"""Transpose a large grid of readings several times, sampling a row after each transpose."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "the transpose copies row i into column i, so every write jumps a full row length and misses the cache"}


def make_grid(n, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 1000, size=(n, n), dtype=np.int64)


def transpose_grid(grid):
    n = grid.shape[0]
    out = np.empty_like(grid)
    for i in range(n):
        out[:, i] = grid[i, :]
    return out


def workload(scale):
    grid = make_grid(2500, 5)
    acc = 0
    for k in range(2 * scale):
        grid = transpose_grid(grid)
        acc += int(grid[k % 50, ::7].sum())
    return acc, int(grid.sum())
