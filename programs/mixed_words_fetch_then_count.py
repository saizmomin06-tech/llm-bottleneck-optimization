"""Fetch generated text snippets from a remote service and count how many times each of a set of words appears."""
import hashlib
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "snippets are fetched one at a time (waiting on latency) and every word is counted by scanning the full word list again (CPU)"}

VOCAB = ["w%03d" % i for i in range(150)]


def fetch_snippet(n):
    time.sleep(0.005)  # stands in for network latency
    h = hashlib.sha256(("s%d" % n).encode()).digest()
    return [VOCAB[b % 150] for b in h] * 6


def workload(scale):
    words = []
    for n in range(30 * scale):
        words += fetch_snippet(n)
    words = words * 19
    counts = {}
    for w in VOCAB:
        counts[w] = sum(1 for x in words if x == w)
    return sum(counts.values()), max(counts.values()), len(words)
