"""Fetch a generated daily price series from a remote service in pieces and find the best single buy-then-sell profit."""
import hashlib
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "the series is downloaded in many small pieces one at a time (waiting on latency) and the best trade is found by testing every buy day against every later day (CPU)"}


def fetch_piece(n):
    time.sleep(0.005)  # stands in for network latency
    h = hashlib.sha256(("p%d" % n).encode()).digest()
    return [100 + (h[i % 32] * 3 + i) % 200 for i in range(110)]


def best_trade(prices):
    best = 0
    for i in range(len(prices)):
        for j in range(i + 1, len(prices)):
            if prices[j] - prices[i] > best:
                best = prices[j] - prices[i]
    return best


def workload(scale):
    prices = []
    for n in range(30 * scale):
        prices += fetch_piece(n)
    return best_trade(prices), len(prices)
