"""Fetch a payload for each of many generated keys from a service that sometimes fails and must be retried."""
import hashlib
import time

META = {"label": "io", "difficulty": "subtle", "cause": "independent requests run strictly one after another, each followed by fixed waits before its retries"}


def request(key, attempt):
    time.sleep(0.003)  # stands in for network latency
    h = hashlib.sha256(("%d:%d" % (key, attempt)).encode()).digest()
    return h[0] % 3 != 0, int.from_bytes(h[1:5], "big")


def fetch_with_retries(key):
    attempt = 0
    while True:
        ok, payload = request(key, attempt)
        if ok:
            return payload, attempt
        attempt += 1
        time.sleep(0.01)


def workload(scale):
    total = 0
    retries = 0
    for key in range(80 * scale):
        payload, attempts = fetch_with_retries(key)
        total += payload % 1000
        retries += attempts
    return total, retries
