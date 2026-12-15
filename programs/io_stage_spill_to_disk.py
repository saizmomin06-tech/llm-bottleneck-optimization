"""Run generated readings through a chain of processing stages and report a digest of the final stage."""
import hashlib
import os
import random
import tempfile

META = {"label": "io", "difficulty": "subtle", "cause": "every stage writes its full output to a file, forces it to disk with fsync, and the next stage reads it back instead of passing the data on in memory"}

STAGES = 30


def stage(values, k):
    return [(v * (k + 3) + k) % 100_003 for v in values]


def spill(path, values):
    with open(path, "wb") as f:
        f.write(b"\n".join(str(v).encode() for v in values))
        f.flush()
        os.fsync(f.fileno())


def load(path):
    with open(path, "rb") as f:
        return [int(x) for x in f.read().split(b"\n")]


def workload(scale):
    rnd = random.Random(15)
    values = [rnd.randrange(100_000) for _ in range(500 * scale)]
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        for k in range(STAGES * scale):
            path = os.path.join(d, "stage%02d.txt" % k)
            spill(path, stage(values, k))
            values = load(path)
    return hashlib.sha256(",".join(map(str, values)).encode()).hexdigest()[:16]
