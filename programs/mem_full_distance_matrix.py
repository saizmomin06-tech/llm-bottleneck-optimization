"""For each generated point on a line, find its nearest other point and total the distances."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "a full n by n distance matrix and several same-size temporaries are built at once, so memory use and traffic grow with n squared"}


def make_points(n, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 10_000_000, size=n, dtype=np.int64)


def nearest(points):
    dist = np.abs(points[:, None] - points[None, :])
    np.fill_diagonal(dist, 1 << 60)
    idx = dist.argmin(axis=1)
    return idx, np.take_along_axis(dist, idx[:, None], axis=1)[:, 0]


def workload(scale):
    pts = make_points(2000 + 800 * scale, 29)
    idx, d = nearest(pts)
    return int(d.sum()), int(idx[::13].sum())
