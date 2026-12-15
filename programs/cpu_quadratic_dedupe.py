"""Remove duplicates by scanning a list for every item (O(n^2)) instead of using a set."""
import random

META = {"label": "cpu", "difficulty": "subtle", "cause": "quadratic membership test on a list; looks like ordinary data handling"}


def workload(scale):
    rnd = random.Random(0)
    items = [rnd.randrange(10**9) for _ in range(4000 * scale)]
    seen = []
    for x in items:
        if x not in seen:
            seen.append(x)
    return len(seen)
