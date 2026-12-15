"""Look up coordinates for generated addresses from a remote service and find the closest pair of addresses."""
import hashlib
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "the coordinate lookups are made one at a time (waiting on latency), and the closest pair is then found by testing every pair of points (CPU)"}


def lookup(address):
    time.sleep(0.005)  # stands in for network latency
    h = hashlib.sha256(("a%d" % address).encode()).digest()
    return int.from_bytes(h[:2], "big"), int.from_bytes(h[2:4], "big")


def closest_pair(points):
    best = None
    for i in range(len(points)):
        xi, yi = points[i]
        for j in range(i + 1, len(points)):
            d = (xi - points[j][0]) ** 2 + (yi - points[j][1]) ** 2
            if best is None or d < best:
                best = d
    return best


def workload(scale):
    points = [lookup(a) for a in range(30 * scale)]
    points = points + [(x + 7 * k, y + 3 * k) for k in range(1, 50) for x, y in points]
    return closest_pair(points), len(points)
