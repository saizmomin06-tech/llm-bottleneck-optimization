"""Serialize and parse the same records over and over; looks like I/O work but never leaves memory."""
import json
import random

META = {"label": "cpu", "difficulty": "subtle", "cause": "repeated JSON encode/decode of in-memory data (serialization looks like I/O)"}


def workload(scale):
    rnd = random.Random(1)
    records = [
        {"id": i, "name": "user%d" % i, "score": rnd.random(), "tags": ["a", "b", "c"], "nested": {"x": i, "y": [1, 2, 3]}}
        for i in range(5000)
    ]
    total = 0
    for _ in range(40 * scale):
        back = json.loads(json.dumps(records))
        total += len(back)
    return total
