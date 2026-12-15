"""Write thousands of tiny files, flush them to disk, then read each one back."""
import os
import tempfile

META = {"label": "io", "difficulty": "subtle", "cause": "many tiny file operations plus a disk sync; syscall-heavy, so it can look CPU-like"}


def workload(scale):
    n = 2000 * scale
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        for i in range(n):
            with open(os.path.join(d, "%d.txt" % i), "w") as f:
                f.write("record %d\n" % i)
        if hasattr(os, "sync"):  # not available on Windows
            os.sync()
        total = 0
        for i in range(n):
            with open(os.path.join(d, "%d.txt" % i)) as f:
                total += len(f.read())
        return total
