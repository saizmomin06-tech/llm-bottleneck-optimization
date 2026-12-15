"""Add up the edit distance between pairs of generated strings."""
import random

META = {"label": "cpu", "difficulty": "obvious", "cause": "recursive edit distance recomputes the same suffix pairs exponentially many times"}


def make_word(rnd, length):
    return "".join(rnd.choice("abcdefgh") for _ in range(length))


def distance(a, b):
    if not a:
        return len(b)
    if not b:
        return len(a)
    if a[0] == b[0]:
        return distance(a[1:], b[1:])
    return 1 + min(distance(a[1:], b), distance(a, b[1:]), distance(a[1:], b[1:]))


def workload(scale):
    rnd = random.Random(23)
    total = 0
    for _ in range(3 * scale):
        total += distance(make_word(rnd, 9), make_word(rnd, 9))
    return total
