"""Alternate a CPU burst with a (simulated) blocking wait; neither dominates."""
import hashlib
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "CPU bursts alternating with I/O waits; roughly half compute, half waiting"}


def workload(scale):
    h = b"seed"
    for _ in range(15 * scale):
        for _ in range(60000):
            h = hashlib.sha256(h).digest()
        time.sleep(0.03)
    return h.hex()[:16]
