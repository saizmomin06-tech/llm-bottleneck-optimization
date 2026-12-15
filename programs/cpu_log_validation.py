"""Check generated log lines against a word-list pattern and count the valid ones."""
import random
import re

META = {"label": "cpu", "difficulty": "subtle", "cause": "regex with nested optional groups backtracks exponentially on lines that fail to match; it looks like cheap validation"}

LINE = re.compile(r"^(\w+\s?)+$")


def make_lines(n, seed):
    rnd = random.Random(seed)
    lines = []
    for _ in range(n):
        words = ["".join(rnd.choice("abcdefghij") for _ in range(rnd.randrange(4, 7)))
                 for _ in range(rnd.randrange(3, 5))]
        line = " ".join(words)
        if rnd.random() < 0.3:
            line += "!"
        lines.append(line)
    return lines


def workload(scale):
    valid = 0
    chars = 0
    for line in make_lines(40 * scale, 5):
        if LINE.match(line):
            valid += 1
            chars += len(line)
    return valid, chars
