"""Download a generated product catalogue page by page and answer many name searches against it."""
import hashlib
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "catalogue pages are fetched one at a time (waiting on latency) and every search scans the whole catalogue in a Python loop (CPU)"}


def fetch_page(n):
    time.sleep(0.005)  # stands in for network latency
    return ["item-%05d" % (int.from_bytes(hashlib.sha256(("%d/%d" % (n, i)).encode()).digest()[:2], "big") % 40_000) for i in range(100)]


def find(catalogue, name):
    for index, item in enumerate(catalogue):
        if item == name:
            return index
    return -1


def workload(scale):
    catalogue = []
    for n in range(25 * scale):
        catalogue += fetch_page(n)
    hits = 0
    for q in range(2500 * scale):
        if find(catalogue, "item-%05d" % ((q * 37) % 40_000)) >= 0:
            hits += 1
    return hits, len(catalogue)
