"""Count how many pairs of generated 2-D points lie within a given radius of each other."""
import math
import random

META = {"label": "cpu", "difficulty": "obvious", "cause": "tests every pair of points in pure Python (quadratic) instead of bucketing points spatially"}


def make_points(n, seed):
    rnd = random.Random(seed)
    return [(rnd.random() * 100.0, rnd.random() * 100.0) for _ in range(n)]


def gap(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


def workload(scale):
    pts = make_points(1100 * scale, 17)
    radius = 1.5
    close = 0
    weight = 0
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            if gap(pts[i], pts[j]) <= radius:
                close += 1
                weight += (i * 31 + j) % 1000
    return close, weight
