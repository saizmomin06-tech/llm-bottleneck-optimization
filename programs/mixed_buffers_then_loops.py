"""Assemble a long series from generated batches and then score it with a per-element rule."""
import numpy as np

META = {"label": "mixed", "difficulty": "subtle", "cause": "the series is grown by repeated concatenation (large copies) and then scored one element at a time in a Python loop (interpreter CPU)"}


def make_batch(rng, size):
    return rng.integers(0, 1000, size=size, dtype=np.int64)


def assemble(batches, size, seed):
    rng = np.random.default_rng(seed)
    series = make_batch(rng, size)
    for _ in range(batches - 1):
        series = np.concatenate([series, make_batch(rng, size)])
    return series


def score(series):
    total = 0
    run = 0
    for v in series.tolist():
        run = (run * 3 + v) % 1009
        if run > 500:
            total += run - 500
    return total


def workload(scale):
    series = assemble(60 * scale, 30_000, 45)
    return score(series), int(series.sum())
