"""Check each file name in a generated list against a remote manifest and report how many are listed and their total size."""
import hashlib
import time

META = {"label": "io", "difficulty": "subtle", "cause": "the manifest service is asked about one name per call, while it can answer a whole list of names in a single call"}


def manifest_lookup(names):
    time.sleep(0.005)  # stands in for network latency
    out = {}
    for n in names:
        h = hashlib.sha256(n.encode()).digest()
        out[n] = int.from_bytes(h[:2], "big") if h[2] % 3 else None
    return out


def check_all(names):
    sizes = {}
    for n in names:
        sizes.update(manifest_lookup([n]))
    return sizes


def workload(scale):
    names = ["file-%05d.bin" % i for i in range(100 * scale)]
    sizes = check_all(names)
    listed = [v for v in sizes.values() if v is not None]
    return len(listed), sum(listed)
