"""Drop invalid readings from a large array by applying a list of validity rules one after another."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "each rule filters the array into a new nearly full-size copy, so a long rule list is a long series of 48 MB copies instead of one combined mask"}

RULES = 40


def load_readings(n, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 1_000_000, size=n, dtype=np.int64)


def clean(data):
    for k in range(RULES):
        data = data[data % (97 + k) != 1]
    return data


def workload(scale):
    total = 0
    count = 0
    for r in range(scale):
        data = clean(load_readings(6_000_000, 70 + r))
        total += int(data.sum())
        count += len(data)
    return total, count
