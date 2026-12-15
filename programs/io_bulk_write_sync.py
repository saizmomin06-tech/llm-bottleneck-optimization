"""Write a large file in 1 MB chunks and flush it to disk at the end."""
import os
import tempfile

META = {"label": "io", "difficulty": "obvious", "cause": "bulk disk writes limited by storage bandwidth"}


def workload(scale):
    chunk = b"\0" * (1 << 20)
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        path = os.path.join(d, "big.bin")
        with open(path, "wb") as f:
            for _ in range(256 * scale):
                f.write(chunk)
            f.flush()
            os.fsync(f.fileno())
        return os.path.getsize(path)
