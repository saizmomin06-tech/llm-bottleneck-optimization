"""Answer minimum-cost path queries from seeded start cells to the corner of a cost grid, moving right or down."""
import random

META = {"label": "cpu", "difficulty": "subtle", "cause": "the memo table is created inside each query so nothing is shared between queries and the same cells are recomputed again and again"}


def make_costs(size, seed):
    rng = random.Random(seed)
    return [[rng.randrange(1, 10) for _ in range(size)] for _ in range(size)]


def column_totals(costs):
    totals = [0] * len(costs[0])
    for row in costs:
        for c, value in enumerate(row):
            totals[c] += value
    return totals


def cheapest(costs, r0, c0):
    last = len(costs) - 1
    memo = {}

    def best(r, c):
        key = (r, c)
        if key in memo:
            return memo[key]
        here = costs[r][c]
        if r == last and c == last:
            value = here
        elif r == last:
            value = here + best(r, c + 1)
        elif c == last:
            value = here + best(r + 1, c)
        else:
            value = here + min(best(r + 1, c), best(r, c + 1))
        memo[key] = value
        return value

    return best(r0, c0)


def workload(scale):
    size = 70
    costs = make_costs(size, 8)
    rng = random.Random(9)
    digest = 0
    total = 0
    for _ in range(320 * scale):
        r0 = rng.randrange(size)
        c0 = rng.randrange(size)
        cost = cheapest(costs, r0, c0)
        total += cost
        digest = (digest * 31 + cost + r0 * 3 + c0) % 1000003
    return (digest, total, max(column_totals(costs)))
