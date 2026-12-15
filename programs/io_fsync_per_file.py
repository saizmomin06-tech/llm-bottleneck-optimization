"""Store generated customer statements as separate small files, then read them all back and total them."""
import os
import random
import tempfile

META = {"label": "io", "difficulty": "subtle", "cause": "each of the many small files is flushed to disk with its own fsync before the next one is started"}


def statement(rnd, i):
    amounts = [rnd.randrange(1, 5000) for _ in range(12)]
    return ("account-%05d\n" % i + "\n".join(str(a) for a in amounts) + "\n").encode()


def store(folder, rnd, count):
    for i in range(count):
        with open(os.path.join(folder, "st%05d.txt" % i), "wb") as f:
            f.write(statement(rnd, i))
            f.flush()
            os.fsync(f.fileno())


def total_all(folder, count):
    total = 0
    for i in range(count):
        with open(os.path.join(folder, "st%05d.txt" % i), "rb") as f:
            lines = f.read().decode().split("\n")
        total += sum(int(x) for x in lines[1:] if x)
    return total


def workload(scale):
    rnd = random.Random(21)
    count = 120 * scale
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        store(d, rnd, count)
        return total_all(d, count)
