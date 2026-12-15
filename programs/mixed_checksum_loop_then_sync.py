"""Compute a rolling checksum over generated data blocks and store each block with its checksum, forcing each store to disk."""
import os
import random
import tempfile

META = {"label": "mixed", "difficulty": "subtle", "cause": "the checksum of every block is computed byte by byte in Python (CPU) and each block is then written and flushed with its own fsync (disk waits)"}


def checksum(data):
    a, b = 1, 0
    for byte in data:
        a = (a + byte) % 65521
        b = (b + a) % 65521
    return (b << 16) | a


def workload(scale):
    rnd = random.Random(71)
    total = 0
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        for i in range(60 * scale):
            block = bytes(rnd.getrandbits(8) for _ in range(20_000))
            c = checksum(block)
            with open(os.path.join(d, "blk%04d.bin" % i), "wb") as f:
                f.write(c.to_bytes(4, "big") + block)
                f.flush()
                os.fsync(f.fileno())
            total = (total + c) % 1_000_000_007
    return total
