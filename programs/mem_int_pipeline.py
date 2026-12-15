"""Apply a chain of offset adjustments to a large array of generated readings and report checksums."""
import numpy as np

META = {"label": "memory", "difficulty": "obvious", "cause": "copies a 48 MB array on every update step instead of updating in place or combining the offsets"}


def load_readings(n, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 1000, size=n, dtype=np.int64)


def apply_offsets(values, offsets):
    for off in offsets:
        updated = values.copy()
        updated += off
        values = updated
    return values


def workload(scale):
    data = load_readings(6_000_000, 41)
    offsets = [(i * 7) % 11 for i in range(12 * scale)]
    out = apply_offsets(data, offsets)
    return int(out.sum()), int(out[::1000].sum())
