"""Sort a large generated table of records by three different keys and report a checksum for each ordering."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "the whole 100-column table is physically reordered for each key, although only a few values are read afterwards"}

COLS = 100


def make_table(n, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 10_000, size=(n, COLS), dtype=np.int64)


def checksum_by_key(table, key_col):
    order = np.argsort(table[:, key_col], kind="stable")
    reordered = table[order]
    return int(reordered[:, 0].sum()), int(reordered[100, 1]), int(reordered[-1, 2])


def workload(scale):
    table = make_table(40_000 * scale, 15)
    return [checksum_by_key(table, k) for k in (3, 17, 42)]
