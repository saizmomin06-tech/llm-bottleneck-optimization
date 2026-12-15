"""Collect readings from many generated batches into one long series and report summary values."""
import numpy as np

META = {"label": "memory", "difficulty": "obvious", "cause": "the series is rebuilt with np.concatenate after every batch, copying everything collected so far each time"}


def read_batch(rng, size):
    return rng.integers(0, 1000, size=size, dtype=np.int64)


def collect(batches, size, seed):
    rng = np.random.default_rng(seed)
    series = read_batch(rng, size)
    for _ in range(batches - 1):
        series = np.concatenate([series, read_batch(rng, size)])
    return series


def workload(scale):
    series = collect(80 * scale, 40_000, 17)
    return int(series.sum()), int(series[::997].sum()), len(series)
