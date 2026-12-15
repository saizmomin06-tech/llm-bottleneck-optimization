"""Process generated work items and save a small result file for each, forcing each file to disk, then total the results."""
import os
import random
import tempfile

META = {"label": "io", "difficulty": "obvious", "cause": "each item's result file is flushed to disk with its own fsync, and the results are only read after all items are done"}


def process(rnd, i):
    return sum(rnd.randrange(100) for _ in range(20)) + i


def save_result(folder, i, value):
    with open(os.path.join(folder, "res%05d.txt" % i), "w") as f:
        f.write(str(value))
        f.flush()
        os.fsync(f.fileno())


def workload(scale):
    rnd = random.Random(53)
    count = 150 * scale
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        for i in range(count):
            save_result(d, i, process(rnd, i))
        total = 0
        for i in range(count):
            with open(os.path.join(d, "res%05d.txt" % i)) as f:
                total += int(f.read())
    return total, count
