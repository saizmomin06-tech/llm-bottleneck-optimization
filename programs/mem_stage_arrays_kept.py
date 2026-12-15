"""Pass generated readings through a chain of processing stages and report a digest of the final stage."""
import numpy as np

META = {"label": "memory", "difficulty": "obvious", "cause": "the output array of every stage is kept in a list for the whole run, although only the last one is ever read"}

STAGES = 40


def stage(x, k):
    return (x * (k + 3) + k) % 1_000_003


def run(n, seed):
    rng = np.random.default_rng(seed)
    x = rng.integers(0, 1_000_000, size=n, dtype=np.int64)
    history = [x]
    for k in range(STAGES):
        history.append(stage(history[-1], k))
    return history


def workload(scale):
    history = run(500_000 * scale, 47)
    last = history[-1]
    return int(last.sum()), int(last[::997].sum())
