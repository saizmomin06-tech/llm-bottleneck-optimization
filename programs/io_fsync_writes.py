"""Append log lines and force each one to disk with fsync."""
import json
import os
import tempfile

META = {"label": "io", "difficulty": "obvious", "cause": "fsync after every small write; time is spent waiting on storage"}


def workload(scale):
    n = 1500 * scale
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        path = os.path.join(d, "log.txt")
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0))
        for i in range(n):
            os.write(fd, (json.dumps({"i": i, "pad": "x" * 200}) + "\n").encode())
            os.fsync(fd)
        os.close(fd)
        return os.path.getsize(path)
