"""Apply daily adjustments to a large generated table and walk through sampled rows in plain Python for a report."""
import numpy as np

META = {"label": "mixed", "difficulty": "subtle", "cause": "the table is copied in full for every day (memory traffic) and sampled rows are then processed value by value in Python (CPU)"}


def make_table(seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 1000, size=(40_000, 100), dtype=np.int64)


def report(table, day):
    total = 0
    for r in range(0, table.shape[0], 10):
        for v in table[r].tolist():
            total += v * (day + 1) % 97
    return total


def workload(scale):
    table = make_table(83)
    acc = 0
    for day in range(8 * scale):
        table = table.copy()
        table += day % 3
        acc += report(table, day)
    return acc, int(table[5, 5])
