"""Fetch generated sales rows for each store from a remote service and total the sales per product with a Python-side loop."""
import hashlib
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "each store is queried in a separate remote call (waiting on latency) and totals are built by scanning all rows once per product (CPU)"}

PRODUCTS = 80


def fetch_store(store):
    time.sleep(0.005)  # stands in for network latency
    h = hashlib.sha256(("st%d" % store).encode()).digest()
    return [(h[i] % PRODUCTS, h[i + 1] + 1) for i in range(0, 30, 2)] * 640


def workload(scale):
    rows = []
    for s in range(25 * scale):
        rows += fetch_store(s)
    totals = {}
    for p in range(PRODUCTS):
        totals[p] = sum(amount for product, amount in rows if product == p)
    return sum(totals.values()), max(totals.values()), len(rows)
