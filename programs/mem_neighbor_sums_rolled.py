"""Smooth a large grid by adding up the eight neighbours of every cell, a few passes in a row."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "each neighbour is fetched with two np.roll calls that each copy the whole 32 MB grid, so a pass is a long series of full-size copies"}

N = 2000


def make_grid(seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 50, size=(N, N), dtype=np.int64)


def smooth(img):
    total = img.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                continue
            total += np.roll(np.roll(img, dy, axis=0), dx, axis=1)
    return total % 1000


def workload(scale):
    img = make_grid(4)
    for _ in range(2 * scale):
        img = smooth(img)
    return int(img.sum()), int(img[::97, ::89].sum())
