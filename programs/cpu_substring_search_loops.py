"""Count how often each of several short patterns occurs in a long generated text, overlaps included."""
import random

META = {"label": "cpu", "difficulty": "subtle", "cause": "every position of the text is compared against each pattern with a new slice, instead of jumping from match to match with a search routine"}

PATTERNS = ["abcab", "cabba", "bbbab", "acacc", "baabc"]


def make_text(n, seed):
    rnd = random.Random(seed)
    return "".join(rnd.choice("abc") for _ in range(n))


def count_overlapping(text, pat):
    m = len(pat)
    hits = 0
    for i in range(len(text) - m + 1):
        if text[i:i + m] == pat:
            hits += 1
    return hits


def workload(scale):
    text = make_text(250_000 * scale, 11)
    counts = [count_overlapping(text, p) for p in PATTERNS]
    return counts, sum(counts)
