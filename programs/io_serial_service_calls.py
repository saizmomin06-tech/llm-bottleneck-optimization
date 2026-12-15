"""Build a small summary for each generated user by asking three independent remote services."""
import hashlib
import time

META = {"label": "io", "difficulty": "subtle", "cause": "three independent remote calls per user and many users are made one after another, so the run waits on latency without using the CPU"}


def call_service(name, user):
    time.sleep(0.005)  # stands in for network latency
    h = hashlib.sha256(("%s:%d" % (name, user)).encode()).digest()
    return int.from_bytes(h[:4], "big") % 1000


def build_summary(user):
    profile = call_service("profile", user)
    orders = call_service("orders", user)
    prefs = call_service("prefs", user)
    return profile * 3 + orders * 2 + prefs


def workload(scale):
    users = range(30 * scale)
    scores = [build_summary(u) for u in users]
    return sum(scores), max(scores)
