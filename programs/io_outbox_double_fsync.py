"""Deliver generated messages to a remote service, recording the progress of each delivery in a local log."""
import hashlib
import os
import tempfile
import time

META = {"label": "io", "difficulty": "subtle", "cause": "two log lines per message are each forced to disk with fsync, one before and one after the remote call, so most of the run is waiting on storage"}


def deliver(message):
    time.sleep(0.005)  # stands in for network latency
    return hashlib.sha256(message.encode()).hexdigest()[:8]


def log_line(f, text):
    f.write(text.encode() + b"\n")
    f.flush()
    os.fsync(f.fileno())


def run(count, folder):
    receipts = []
    with open(os.path.join(folder, "outbox.log"), "ab") as f:
        for i in range(count):
            message = "m%05d" % i
            log_line(f, "intent " + message)
            receipts.append(deliver(message))
            log_line(f, "done " + message)
    return receipts


def workload(scale):
    with tempfile.TemporaryDirectory(dir=os.environ.get("BENCH_TMP")) as d:
        receipts = run(50 * scale, d)
        with open(os.path.join(d, "outbox.log"), "rb") as f:
            size = len(f.read())
    return hashlib.sha256("".join(receipts).encode()).hexdigest()[:16], size
