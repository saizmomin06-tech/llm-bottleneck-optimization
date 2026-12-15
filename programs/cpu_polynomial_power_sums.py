"""Evaluate a long polynomial with integer coefficients at many points, working modulo a prime."""
import random

META = {"label": "cpu", "difficulty": "subtle", "cause": "each term is built with its own power computation for every point instead of folding the coefficients in one pass"}

MOD = 1_000_003


def make_coefficients(n, seed):
    rnd = random.Random(seed)
    return [rnd.randrange(MOD) for _ in range(n)]


def evaluate(coeffs, x):
    total = 0
    for k, c in enumerate(coeffs):
        total = (total + c * pow(x, k, MOD)) % MOD
    return total


def workload(scale):
    coeffs = make_coefficients(800, 21)
    values = [evaluate(coeffs, x) for x in range(2, 2 + 500 * scale)]
    return sum(values) % MOD, values[0], values[-1]
