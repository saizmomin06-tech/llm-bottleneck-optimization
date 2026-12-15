"""Average many generated sensor frames into one summary frame and report a few of its values."""
import numpy as np

META = {"label": "memory", "difficulty": "obvious", "cause": "all frames are kept in a list and then stacked into one big array, so memory use is two copies of every frame at once"}

SIDE = 400


def make_frame(rng):
    return rng.integers(0, 256, size=(SIDE, SIDE), dtype=np.int64)


def mean_frame(count, seed):
    rng = np.random.default_rng(seed)
    frames = [make_frame(rng) for _ in range(count)]
    stack = np.stack(frames)
    return stack.sum(axis=0) // count


def workload(scale):
    m = mean_frame(60 * scale, 9)
    return int(m.sum()), int(m[10, 10]), int(m[SIDE - 1, SIDE - 1])
