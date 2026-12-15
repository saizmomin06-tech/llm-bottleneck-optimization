"""Store each generated record in three replica folders and report a checksum of everything stored."""
import os
import random
import tempfile
import zlib

META = {"label": "io", "difficulty": "subtle", "cause": "each record is written and forced to disk in the three replicas one after another although the replicas are independent"}

REPLICAS = 3


def make_record(rnd, i):
    return ("rec-%05d:" % i + "".join(rnd.choice("qrstuv") for _ in range(200))).encode()


def write_durable(path, data):
    with open(path, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def store(folders, i, data):
    for folder in folders:
        write_durable(os.path.join(folder, "r%05d.dat" % i), data)


def workload(scale):
    rnd = random.Random(23)
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        folders = []
        for r in range(REPLICAS):
            p = os.path.join(d, "replica%d" % r)
            os.mkdir(p)
            folders.append(p)
        count = 40 * scale
        for i in range(count):
            store(folders, i, make_record(rnd, i))
        check = 0
        for r in range(REPLICAS):
            for i in range(count):
                with open(os.path.join(folders[r], "r%05d.dat" % i), "rb") as f:
                    check = (check + zlib.crc32(f.read())) % 1_000_000_007
    return check, count
