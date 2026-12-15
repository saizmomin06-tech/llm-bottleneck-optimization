"""Copy several generated files into a backup folder and report a checksum of the copies."""
import os
import random
import tempfile
import zlib

META = {"label": "io", "difficulty": "subtle", "cause": "files are copied in 4 KB pieces and forced to disk after every piece instead of after the whole file"}

CHUNK = 4096


def make_file(path, size, seed):
    rnd = random.Random(seed)
    with open(path, "wb") as f:
        f.write(bytes(rnd.getrandbits(8) for _ in range(256)) * (size // 256))


def copy_durable(src, dst):
    with open(src, "rb") as fin, open(dst, "wb") as fout:
        while True:
            piece = fin.read(CHUNK)
            if not piece:
                break
            fout.write(piece)
            fout.flush()
            os.fsync(fout.fileno())


def workload(scale):
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        check = 0
        for i in range(3 * scale):
            src = os.path.join(d, "src%d.bin" % i)
            dst = os.path.join(d, "dst%d.bin" % i)
            make_file(src, 256 * 1024, i)
            copy_durable(src, dst)
            with open(dst, "rb") as f:
                check = (check + zlib.crc32(f.read())) % 1_000_000_007
    return check
