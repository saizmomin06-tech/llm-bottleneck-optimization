"""Build a large in-memory buffer, then write it to disk and force it out."""
import os
import tempfile

META = {"label": "mixed", "difficulty": "subtle", "cause": "a large allocation (memory) followed by a forced disk write (I/O)"}


def workload(scale):
    size = 120_000_000 * scale
    buf = bytearray(size)
    for i in range(0, size, 4096):
        buf[i] = i & 255
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        path = os.path.join(d, "dump.bin")
        with open(path, "wb") as f:
            f.write(buf)
            f.flush()
            os.fsync(f.fileno())
        return os.path.getsize(path)
