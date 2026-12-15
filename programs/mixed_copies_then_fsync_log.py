"""Apply daily adjustments to a large table of balances and log a checkpoint line for every day."""
import os
import tempfile
import zlib

import numpy as np

META = {"label": "mixed", "difficulty": "subtle", "cause": "the 40 MB table is copied for every day (memory traffic) and each day's checkpoint line is forced to disk with fsync (disk waits)"}


def load_balances(seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 10_000, size=5_000_000, dtype=np.int64)


def run(days, folder):
    table = load_balances(81)
    path = os.path.join(folder, "checkpoints.log")
    with open(path, "ab") as log:
        for day in range(days):
            nxt = table.copy()
            nxt += day % 5
            table = nxt
            log.write(("%d %d\n" % (day, int(table[::5000].sum()))).encode())
            log.flush()
            os.fsync(log.fileno())
    with open(path, "rb") as f:
        return zlib.crc32(f.read()), int(table.sum())


def workload(scale):
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        return run(12 * scale, d)
