"""Naive recursive Fibonacci: the same subproblems are recomputed exponentially many times."""
META = {"label": "cpu", "difficulty": "obvious", "cause": "exponential recursion without memoization"}


def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


def workload(scale):
    return fib(29 + scale)
