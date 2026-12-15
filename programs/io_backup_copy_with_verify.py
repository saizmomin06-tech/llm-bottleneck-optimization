"""Back up many small generated files and confirm that each backup matches its original."""
import os
import random
import tempfile
import zlib

META = {"label": "io", "difficulty": "subtle", "cause": "every small file is copied with its own fsync and then immediately read back for comparison, so each file costs a disk flush and an extra pair of reads"}


def make_files(folder, count, seed):
    rnd = random.Random(seed)
    for i in range(count):
        with open(os.path.join(folder, "f%04d.dat" % i), "wb") as f:
            f.write(bytes(rnd.getrandbits(8) for _ in range(64)) * 128)


def backup_one(src, dst):
    with open(src, "rb") as fin:
        data = fin.read()
    with open(dst, "wb") as fout:
        fout.write(data)
        fout.flush()
        os.fsync(fout.fileno())
    with open(dst, "rb") as f:
        return f.read() == data


def workload(scale):
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        src = os.path.join(d, "src")
        dst = os.path.join(d, "dst")
        os.mkdir(src)
        os.mkdir(dst)
        count = 120 * scale
        make_files(src, count, 29)
        ok = sum(backup_one(os.path.join(src, "f%04d.dat" % i), os.path.join(dst, "f%04d.dat" % i)) for i in range(count))
        check = 0
        for i in range(count):
            with open(os.path.join(dst, "f%04d.dat" % i), "rb") as f:
                check = (check + zlib.crc32(f.read())) % 1_000_000_007
    return ok, check
