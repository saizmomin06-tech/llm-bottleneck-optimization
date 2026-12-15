"""Fetch a record for each generated order from a remote service, then match orders to warehouse stock."""
import hashlib
import random
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "one remote call is made per order (waiting on latency) and orders are then matched to stock by scanning a list for each order (CPU)"}


def fetch_record(order_id):
    time.sleep(0.003)  # stands in for network latency
    return int.from_bytes(hashlib.sha256(("o%d" % order_id).encode()).digest()[:2], "big") % 3000


def match(orders, stock):
    matched = 0
    for sku in orders:
        for item, qty in stock:
            if item == sku:
                matched += qty
                break
    return matched


def workload(scale):
    rnd = random.Random(72)
    stock = [(i, rnd.randrange(1, 50)) for i in range(2500)]
    orders = [fetch_record(n) for n in range(40 * scale)]
    orders = orders * 500
    return match(orders, stock), len(orders)
