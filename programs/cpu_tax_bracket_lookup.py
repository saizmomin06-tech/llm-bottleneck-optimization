"""Compute the tax owed on a long list of generated incomes using a fixed table of brackets."""
import random

META = {"label": "cpu", "difficulty": "obvious", "cause": "each income is matched to its bracket by scanning the whole bracket list instead of a binary search"}

BRACKETS = [(i * 2500, 5 + (i * 7) % 31) for i in range(60)]


def make_incomes(n, seed):
    rnd = random.Random(seed)
    return [rnd.randrange(0, 150_000) for _ in range(n)]


def rate_for(income):
    rate = BRACKETS[0][1]
    for floor, r in BRACKETS:
        if income >= floor:
            rate = r
    return rate


def total_tax(incomes):
    return sum(income * rate_for(income) // 100 for income in incomes)


def workload(scale):
    incomes = make_incomes(40_000 * scale, 17)
    return total_tax(incomes), len(incomes)
