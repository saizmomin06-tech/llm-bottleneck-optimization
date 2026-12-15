"""For every day in a generated price history, find how many consecutive earlier days had a price no higher than that day."""
import random

META = {"label": "cpu", "difficulty": "subtle", "cause": "each day walks backwards through the earlier days one at a time, so rising prices make the total work quadratic instead of using a stack"}


def make_prices(n, seed):
    rnd = random.Random(seed)
    return [i * 3 + rnd.randrange(0, 4) for i in range(n)]


def spans(prices):
    result = []
    for i in range(len(prices)):
        span = 1
        j = i - 1
        while j >= 0 and prices[j] <= prices[i]:
            span += 1
            j -= 1
        result.append(span)
    return result


def workload(scale):
    s = spans(make_prices(2000 * scale, 5))
    return sum(s), max(s), s[len(s) // 2]
