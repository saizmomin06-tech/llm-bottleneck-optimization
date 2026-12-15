"""Download generated log pages from a remote service, then count distinct request keys across all pages."""
import hashlib
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "pages are fetched one at a time (waiting on latency), and the distinct-key count then scans a growing list for every line (CPU)"}


def fetch_page(n):
    time.sleep(0.004)  # stands in for network latency
    lines = []
    for i in range(2000):
        h = hashlib.sha256(("%d/%d" % (n, i)).encode()).digest()
        lines.append("key%04d %d" % (int.from_bytes(h[:2], "big") % 1200, h[2]))
    return lines


def distinct_keys(pages):
    seen = []
    weight = 0
    for page in pages:
        for line in page:
            key, value = line.split(" ")
            weight += int(value)
            if key not in seen:
                seen.append(key)
    return len(seen), weight


def workload(scale):
    pages = [fetch_page(n) for n in range(30 * scale)]
    return distinct_keys(pages)
