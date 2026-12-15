"""Format generated report rows into fixed-width text lines and save each page of the report, forcing every page to disk."""
import os
import random
import tempfile
import zlib

META = {"label": "mixed", "difficulty": "subtle", "cause": "rows are padded and joined with repeated string concatenation (CPU) and every page is flushed to disk with its own fsync (disk waits)"}


def format_row(rnd):
    line = ""
    for width in (12, 8, 20, 10):
        cell = str(rnd.randrange(10 ** 6))
        line = line + cell + " " * (width - len(cell))
    return line


def workload(scale):
    rnd = random.Random(73)
    check = 0
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        for page in range(40 * scale):
            text = "\n".join(format_row(rnd) for _ in range(1500))
            with open(os.path.join(d, "page%03d.txt" % page), "w") as f:
                f.write(text)
                f.flush()
                os.fsync(f.fileno())
            check = (check + zlib.crc32(text.encode())) % 1_000_000_007
    return check
