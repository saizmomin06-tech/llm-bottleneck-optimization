"""Append generated journal entries to a file, making each one durable, and checksum the final file."""
import os
import random
import tempfile
import zlib

META = {"label": "io", "difficulty": "obvious", "cause": "the journal is reopened and forced to disk with fsync after every single entry"}


def entry(rnd, i):
    return ("%06d|%s|%d\n" % (i, "".join(rnd.choice("klmnop") for _ in range(30)), rnd.randrange(10_000))).encode()


def append_entry(path, line):
    with open(path, "ab") as f:
        f.write(line)
        f.flush()
        os.fsync(f.fileno())


def workload(scale):
    rnd = random.Random(14)
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        path = os.path.join(d, "journal.log")
        for i in range(250 * scale):
            append_entry(path, entry(rnd, i))
        with open(path, "rb") as f:
            data = f.read()
    return zlib.crc32(data), len(data)
