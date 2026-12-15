"""Poll a remote sensor service for generated readings and compute a moving average over all readings."""
import hashlib
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "readings are polled one batch at a time (waiting on latency) and each moving average re-adds its whole window in a Python loop (CPU)"}

WINDOW = 3000


def poll(batch):
    time.sleep(0.005)  # stands in for network latency
    h = hashlib.sha256(("b%d" % batch).encode()).digest()
    return [h[i % 32] * 4 + i for i in range(256)]


def moving_average(values):
    out = []
    for i in range(len(values) - WINDOW + 1):
        total = 0
        for v in values[i:i + WINDOW]:
            total += v
        out.append(total // WINDOW)
    return out


def workload(scale):
    readings = []
    for b in range(30 * scale):
        readings += poll(b)
    avg = moving_average(readings)
    return sum(avg), avg[0], avg[-1]
