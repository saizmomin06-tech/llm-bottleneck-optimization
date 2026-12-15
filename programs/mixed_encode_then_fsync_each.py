"""Encode generated records as text lines and append each one to a log file, forcing every line to disk."""
import os
import random
import tempfile
import zlib

META = {"label": "mixed", "difficulty": "subtle", "cause": "every record is built with character-by-character formatting (CPU) and then flushed to disk with its own fsync (disk waits)"}


def make_record(rnd, i):
    fields = [rnd.randrange(100_000) for _ in range(2500)]
    return i, fields


def encode(record):
    i, fields = record
    out = "%06d" % i
    for f in fields:
        out += "|"
        for digit in str(f):
            out += chr(ord(digit) + 17)
    return out + "\n"


def workload(scale):
    rnd = random.Random(61)
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        path = os.path.join(d, "records.log")
        with open(path, "ab") as f:
            for i in range(100 * scale):
                f.write(encode(make_record(rnd, i)).encode())
                f.flush()
                os.fsync(f.fileno())
        with open(path, "rb") as f:
            data = f.read()
    return zlib.crc32(data), len(data)
