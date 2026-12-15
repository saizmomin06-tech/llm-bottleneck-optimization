"""Write generated sorted runs to disk, forcing each to storage, and then merge all runs into one sorted list in Python."""
import os
import random
import tempfile

META = {"label": "mixed", "difficulty": "subtle", "cause": "every sorted run is written in pieces with an fsync after each piece (disk waits) and the merge repeatedly scans the heads of all runs in Python (CPU)"}


def write_run(folder, i, rnd):
    values = sorted(rnd.randrange(1_000_000) for _ in range(1500))
    with open(os.path.join(folder, "run%03d.txt" % i), "w") as f:
        for start in range(0, len(values), 250):
            f.write("\n".join(map(str, values[start:start + 250])) + ("\n" if start + 250 < len(values) else ""))
            f.flush()
            os.fsync(f.fileno())


def read_run(folder, i):
    with open(os.path.join(folder, "run%03d.txt" % i)) as f:
        return [int(x) for x in f.read().split("\n")]


def merge(runs):
    positions = [0] * len(runs)
    out = []
    while True:
        best = None
        for r in range(len(runs)):
            if positions[r] < len(runs[r]) and (best is None or runs[r][positions[r]] < runs[best][positions[best]]):
                best = r
        if best is None:
            return out
        out.append(runs[best][positions[best]])
        positions[best] += 1


def workload(scale):
    rnd = random.Random(107)
    count = 28 * scale
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        for i in range(count):
            write_run(d, i, rnd)
        merged = merge([read_run(d, i) for i in range(count)])
    return len(merged), merged[0], merged[-1], merged[len(merged) // 2]
