"""Count primes with trial division instead of a sieve."""
import math

META = {"label": "cpu", "difficulty": "obvious", "cause": "trial division loop in pure Python instead of a sieve"}


def is_prime(n):
    if n < 2:
        return False
    for d in range(2, math.isqrt(n) + 1):
        if n % d == 0:
            return False
    return True


def workload(scale):
    limit = 100000 * scale
    return sum(1 for n in range(limit) if is_prime(n))
