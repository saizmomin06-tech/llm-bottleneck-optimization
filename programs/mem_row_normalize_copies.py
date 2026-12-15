"""Standardise the rows of a large generated table of readings and report summary values."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "each step of the standardisation creates a new full-size array (centred, scaled, shifted, clipped) instead of updating one array in place"}


def make_table(rows, cols, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 1000, size=(rows, cols), dtype=np.int64).astype(np.float64)


def standardise(x):
    centred = x - x.mean(axis=1, keepdims=True)
    scaled = centred / (x.std(axis=1, keepdims=True) + 1.0)
    shifted = scaled + 3.0
    return np.clip(shifted, 0.0, 6.0)


def workload(scale):
    x = make_table(4000, 500 * scale, 33)
    out = standardise(x)
    return round(float(out.sum()), 2), round(float(out[100, :50].sum()), 3)
