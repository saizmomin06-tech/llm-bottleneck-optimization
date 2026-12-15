"""Fetch generated availability windows from a remote calendar service and count conflicting pairs."""
import hashlib
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "windows are fetched one person at a time (waiting on latency) and conflicts are counted by comparing every pair of windows (CPU)"}


def fetch_windows(person):
    time.sleep(0.005)  # stands in for network latency
    h = hashlib.sha256(("w%d" % person).encode()).digest()
    return [(h[i] * 4, h[i] * 4 + 20 + h[i + 1] % 50) for i in range(0, 30, 2)]


def count_conflicts(windows):
    n = 0
    for i in range(len(windows)):
        a0, a1 = windows[i]
        for j in range(i + 1, len(windows)):
            b0, b1 = windows[j]
            if a0 < b1 and b0 < a1:
                n += 1
    return n


def workload(scale):
    windows = []
    for p in range(30 * scale):
        windows += fetch_windows(p)
    windows = windows * 6
    return count_conflicts(windows), len(windows)
