"""Build a large list of Python floats and sort it twice: heavy footprint plus real compute."""
import random

META = {"label": "mixed", "difficulty": "subtle", "cause": "large Python-object footprint combined with comparison-heavy sorting"}


def workload(scale):
    rnd = random.Random(3)
    values = [rnd.random() for _ in range(1_000_000 * scale)]
    a = sorted(values)
    b = sorted(values, reverse=True)
    return round(a[0] + b[0], 9)
