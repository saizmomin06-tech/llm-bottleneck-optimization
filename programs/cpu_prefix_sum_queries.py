"""Answer many range-total queries over a long series of daily sales figures."""
import random

META = {"label": "cpu", "difficulty": "obvious", "cause": "every query re-adds all the values in its range one by one instead of using running totals"}


def make_series(n, seed):
    rnd = random.Random(seed)
    return [rnd.randrange(1000) for _ in range(n)]


def make_queries(n, count, seed):
    rnd = random.Random(seed)
    out = []
    for _ in range(count):
        lo = rnd.randrange(n // 2)
        out.append((lo, lo + rnd.randrange(n // 4, n // 2)))
    return out


def answer(series, queries):
    results = []
    for lo, hi in queries:
        total = 0
        for v in series[lo:hi]:
            total += v
        results.append(total)
    return results


def workload(scale):
    series = make_series(20_000, 1)
    results = answer(series, make_queries(20_000, 500 * scale, 2))
    return sum(results), results[0], results[-1]
