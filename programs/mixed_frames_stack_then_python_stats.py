"""Average generated sensor frames into one summary frame and compute a spread statistic in plain Python."""
import numpy as np

META = {"label": "mixed", "difficulty": "subtle", "cause": "all frames are kept and stacked into one big array (memory) and the spread is then computed value by value in Python over several rows (CPU)"}

SIDE = 600


def mean_and_spread(count, seed):
    rng = np.random.default_rng(seed)
    frames = [rng.integers(0, 256, size=(SIDE, SIDE), dtype=np.int64) for _ in range(count)]
    stack = np.stack(frames)
    mean = stack.sum(axis=0) // count
    spread = 0
    for r in range(SIDE):
        for v in mean[r].tolist():
            spread += (v - 128) * (v - 128)
    return int(mean.sum()), spread


def workload(scale):
    return mean_and_spread(30 * scale, 97)
