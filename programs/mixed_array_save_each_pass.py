"""Smooth a large generated array in several passes and save a checkpoint file after every pass."""
import os
import tempfile
import zlib

import numpy as np

META = {"label": "mixed", "difficulty": "subtle", "cause": "each pass allocates several 40 MB temporaries (memory traffic) and a 10 MB checkpoint is then saved and forced to disk with fsync (disk waits)"}


def make_array(seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 1000, size=5_000_000, dtype=np.int64)


def smooth(x):
    a = np.roll(x, 1)
    b = np.roll(x, -1)
    return (x + a + b) // 3


def workload(scale):
    x = make_array(101)
    check = 0
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        for p in range(4 * scale):
            x = smooth(x)
            path = os.path.join(d, "pass%02d.npy" % p)
            with open(path, "wb") as f:
                np.save(f, x[::4])
                f.flush()
                os.fsync(f.fileno())
            check = (check + int(x[::1000].sum())) % 1_000_000_007
    return check, int(x.sum())
