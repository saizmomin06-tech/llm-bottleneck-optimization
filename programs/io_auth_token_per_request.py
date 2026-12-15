"""Fetch a set of values for each of several generated users from a remote data service that requires a token."""
import hashlib
import time

META = {"label": "io", "difficulty": "subtle", "cause": "a new token is requested from the remote service before every single data request, although one token works for all of a user's requests"}


def fetch_token(user):
    time.sleep(0.005)  # stands in for network latency
    return hashlib.sha256(("token-%d" % user).encode()).hexdigest()[:12]


def fetch_value(token, key):
    time.sleep(0.005)  # stands in for network latency
    return int.from_bytes(hashlib.sha256((token + ":" + str(key)).encode()).digest()[:3], "big") % 1000


def get_values(user, keys):
    return [fetch_value(fetch_token(user), k) for k in keys]


def workload(scale):
    total = 0
    for user in range(4):
        total += sum(get_values(user, range(20 * scale)))
    return total
