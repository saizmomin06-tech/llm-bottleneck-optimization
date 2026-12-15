"""Build a large dictionary from generated records and answer many lookups with a small Python rule."""
import random

META = {"label": "mixed", "difficulty": "subtle", "cause": "a dictionary of several hundred thousand records with string keys has a large footprint, and every lookup then runs a Python-level rule over the record (CPU)"}


def build(n, seed):
    rnd = random.Random(seed)
    return {"key%07d" % i: [rnd.randrange(1000) for _ in range(6)] for i in range(n)}


def score(record):
    s = 0
    for v in record:
        s += v * v % 13
    return s


def workload(scale):
    table = build(250_000 * scale, 89)
    keys = ["key%07d" % ((q * 7919) % (250_000 * scale)) for q in range(200_000)]
    return sum(score(table[k]) for k in keys), len(table)
