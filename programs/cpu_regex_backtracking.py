"""A regex with nested quantifiers that backtracks exponentially on non-matching input."""
import re

META = {"label": "cpu", "difficulty": "subtle", "cause": "catastrophic regex backtracking; looks like ordinary text-processing cost"}


def workload(scale):
    pattern = re.compile(r"(a+)+$")
    text = "a" * (22 + scale) + "b"
    return 1 if pattern.match(text) else 0
