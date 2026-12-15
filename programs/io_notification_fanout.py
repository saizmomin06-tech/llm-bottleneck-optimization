"""Deliver a generated announcement to every subscriber through a remote messaging service."""
import hashlib
import time

META = {"label": "io", "difficulty": "obvious", "cause": "subscribers are contacted strictly one after another although the deliveries are independent"}


def deliver(subscriber, message):
    time.sleep(0.005)  # stands in for network latency
    return hashlib.sha256(("%d:%s" % (subscriber, message)).encode()).hexdigest()[:8]


def announce(subscribers, message):
    receipts = []
    for s in subscribers:
        receipts.append(deliver(s, message))
    return receipts


def workload(scale):
    receipts = []
    for n in range(3):
        receipts += announce(range(40 * scale), "announcement-%d" % n)
    return hashlib.sha256("".join(receipts).encode()).hexdigest()[:16], len(receipts)
