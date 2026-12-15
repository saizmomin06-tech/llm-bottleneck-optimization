"""Write generated sensor records to a log file one at a time, then report the file's size and checksum."""
import json
import os
import random
import tempfile
import zlib

META = {"label": "io", "difficulty": "obvious", "cause": "forces every record to disk with its own fsync; the JSON formatting looks expensive but is not the bottleneck"}


def make_record(rnd, i):
    return {"id": i, "sensor": "s%02d" % rnd.randrange(40), "value": round(rnd.random() * 100, 3),
            "tags": [rnd.randrange(10) for _ in range(5)]}


def workload(scale):
    rnd = random.Random(12)
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        path = os.path.join(d, "readings.log")
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0))
        for i in range(400 * scale):
            line = json.dumps(make_record(rnd, i), sort_keys=True) + "\n"
            os.write(fd, line.encode())
            os.fsync(fd)
        os.close(fd)
        with open(path, "rb") as f:
            data = f.read()
    return len(data), zlib.crc32(data)
