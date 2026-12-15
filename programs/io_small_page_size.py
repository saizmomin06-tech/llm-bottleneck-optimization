"""Download every record from a paged remote listing and checksum the records in order."""
import hashlib
import time

META = {"label": "io", "difficulty": "subtle", "cause": "records are requested ten at a time although the service accepts pages of up to 200, so most of the run is round-trip waiting"}

MAX_PAGE = 200


def fetch_page(cursor, size, total):
    if size > MAX_PAGE:
        raise ValueError("page too large")
    time.sleep(0.004)  # stands in for network latency
    stop = min(cursor + size, total)
    return [hashlib.sha256(("rec-%d" % i).encode()).digest()[0] for i in range(cursor, stop)], stop


def fetch_all(total):
    cursor = 0
    records = []
    while cursor < total:
        page, cursor = fetch_page(cursor, 10, total)
        records.extend(page)
    return records


def workload(scale):
    records = fetch_all(1200 * scale)
    return len(records), sum(r * (i % 7 + 1) for i, r in enumerate(records))
