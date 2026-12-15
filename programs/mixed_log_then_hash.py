"""Write generated audit records to disk, then use the file's checksum to seed a long hash chain."""
import hashlib
import os
import random
import tempfile
import zlib

META = {"label": "mixed", "difficulty": "subtle", "cause": "a per-record fsync phase followed by an inherently sequential hash chain; fixing only one phase leaves the other"}


def audit_line(rnd, i):
    return "%d|%s|%d\n" % (i, "".join(rnd.choice("abcdef") for _ in range(24)), rnd.randrange(1000))


def workload(scale):
    rnd = random.Random(31)
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        path = os.path.join(d, "audit.log")
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0))
        for i in range(250 * scale):
            os.write(fd, audit_line(rnd, i).encode())
            os.fsync(fd)
        os.close(fd)
        with open(path, "rb") as f:
            seed = zlib.crc32(f.read())
    h = seed.to_bytes(4, "big")
    for _ in range(600_000 * scale):
        h = hashlib.sha256(h).digest()
    return h.hex()[:16]
