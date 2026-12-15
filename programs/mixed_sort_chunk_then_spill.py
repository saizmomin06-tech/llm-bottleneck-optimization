"""Sort generated chunks of numbers with a simple insertion sort and write each sorted chunk to its own file."""
import os
import random
import tempfile

META = {"label": "mixed", "difficulty": "subtle", "cause": "each chunk is sorted with a quadratic insertion sort in Python (CPU) and then written and flushed to disk with fsync before the next chunk starts (disk waits)"}


def insertion_sort(values):
    out = list(values)
    for i in range(1, len(out)):
        v = out[i]
        j = i - 1
        while j >= 0 and out[j] > v:
            out[j + 1] = out[j]
            j -= 1
        out[j + 1] = v
    return out


def workload(scale):
    rnd = random.Random(67)
    checks = 0
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        for c in range(35 * scale):
            chunk = insertion_sort([rnd.randrange(1_000_000) for _ in range(400)])
            path = os.path.join(d, "run%03d.txt" % c)
            with open(path, "w") as f:
                f.write("\n".join(map(str, chunk)))
                f.flush()
                os.fsync(f.fileno())
            checks += chunk[len(chunk) // 2]
    return checks
