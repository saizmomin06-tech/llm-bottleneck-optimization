"""Compress generated report blocks and store each compressed block in a file, then verify the stored bytes."""
import os
import random
import tempfile
import zlib

META = {"label": "mixed", "difficulty": "subtle", "cause": "every block is compressed at the slowest level (CPU) and then written to its own file and flushed with fsync (disk waits), strictly one after another"}


def make_block(rnd, size):
    words = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel"]
    return " ".join(rnd.choice(words) + str(rnd.randrange(100)) for _ in range(size)).encode()


def store(folder, blocks):
    sizes = []
    for i, block in enumerate(blocks):
        packed = zlib.compress(block, 9)
        with open(os.path.join(folder, "blk%04d.z" % i), "wb") as f:
            f.write(packed)
            f.flush()
            os.fsync(f.fileno())
        sizes.append(len(packed))
    return sizes


def workload(scale):
    rnd = random.Random(61)
    blocks = [make_block(rnd, 12_000) for _ in range(12 * scale)]
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        sizes = store(d, blocks)
        check = 0
        for i, block in enumerate(blocks):
            with open(os.path.join(d, "blk%04d.z" % i), "rb") as f:
                check += zlib.crc32(zlib.decompress(f.read())) % 1000
    return sum(sizes), check
