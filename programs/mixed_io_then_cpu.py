"""Two separate phases of similar length: flush log lines to disk, then crunch hashes."""
import hashlib
import json
import os
import tempfile

META = {"label": "mixed", "difficulty": "subtle", "cause": "an I/O-bound phase followed by a CPU-bound phase; neither dominates overall"}


def workload(scale):
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        fd = os.open(os.path.join(d, "log.txt"), os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0))
        for i in range(1000 * scale):
            os.write(fd, (json.dumps({"i": i, "pad": "x" * 200}) + "\n").encode())
            os.fsync(fd)
        os.close(fd)
    h = b"seed"
    for _ in range(600_000 * scale):
        h = hashlib.sha256(h).digest()
    return h.hex()[:16]
