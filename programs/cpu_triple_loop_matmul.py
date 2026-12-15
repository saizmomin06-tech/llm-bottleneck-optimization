"""Multiply two generated square matrices of integers and report a few summary values of the product."""
import random

META = {"label": "cpu", "difficulty": "obvious", "cause": "the product is computed with three nested pure-Python loops over lists instead of an array library"}


def make_matrix(n, seed):
    rnd = random.Random(seed)
    return [[rnd.randrange(-9, 10) for _ in range(n)] for _ in range(n)]


def multiply(a, b):
    n = len(a)
    out = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            total = 0
            for k in range(n):
                total += a[i][k] * b[k][j]
            out[i][j] = total
    return out


def workload(scale):
    n = 70 + 20 * scale
    c = multiply(make_matrix(n, 3), make_matrix(n, 4))
    return sum(c[i][i] for i in range(n)), sum(map(sum, c)), c[n // 2][n // 3]
