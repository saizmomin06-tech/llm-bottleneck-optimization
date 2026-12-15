"""Build a large list of generated order tuples and report the first and last order under three different sort keys."""
import random

META = {"label": "mixed", "difficulty": "subtle", "cause": "a list of hundreds of thousands of Python tuples is held in memory (large footprint) and sorted three times with a Python key function (CPU)"}


def make_orders(n, seed):
    rnd = random.Random(seed)
    return [(rnd.randrange(10_000), rnd.randrange(1_000), "cust%05d" % rnd.randrange(50_000), rnd.randrange(100)) for _ in range(n)]


def workload(scale):
    orders = make_orders(250_000 * scale, 79)
    by_amount = sorted(orders, key=lambda o: (o[0], o[1]))
    by_customer = sorted(orders, key=lambda o: (o[2], o[3]))
    by_mixed = sorted(orders, key=lambda o: o[0] * 7 + o[1] * 3 + o[3])
    return by_amount[0], by_amount[-1], by_customer[0], by_customer[-1], by_mixed[0]
