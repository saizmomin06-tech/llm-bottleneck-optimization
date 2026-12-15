"""Parse a large binary blob made of fixed-size tagged records and list a short digest of each record."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "each loop step slices off the unread tail of an immutable bytes object, copying all remaining data every time"}

RECORDS = 500


def make_blob(size, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 256, size=RECORDS * (1 + size), dtype=np.uint8).tobytes()


def parse_all(blob, size):
    digests = []
    while blob:
        tag, body, blob = blob[0], blob[1:1 + size], blob[1 + size:]
        digests.append((tag, sum(body[:16])))
    return digests


def workload(scale):
    size = 20_000 * scale
    blob = make_blob(size, 3)
    digests = parse_all(blob, size)
    return len(digests), sum(t for t, _ in digests), sum(d for _, d in digests)
