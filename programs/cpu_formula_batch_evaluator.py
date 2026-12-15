"""Evaluate a set of integer formulas over many seeded input rows and total the results."""
import random

META = {"label": "cpu", "difficulty": "subtle", "cause": "every evaluation re-tokenizes and re-parses the formula text character by character instead of compiling each formula once"}

PRECEDENCE = {"+": 1, "-": 1, "*": 2, "%": 2}
VARIABLES = ("a", "b", "c", "d")


def tokenize(text):
    tokens = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == " ":
            i += 1
        elif ch.isdigit():
            j = i
            while j < len(text) and text[j].isdigit():
                j += 1
            tokens.append(("num", int(text[i:j])))
            i = j
        elif ch.isalpha():
            tokens.append(("var", ch))
            i += 1
        else:
            tokens.append(("op", ch))
            i += 1
    return tokens


def to_postfix(tokens):
    out = []
    stack = []
    for kind, val in tokens:
        if kind != "op":
            out.append((kind, val))
        elif val == "(":
            stack.append(val)
        elif val == ")":
            while stack[-1] != "(":
                out.append(("op", stack.pop()))
            stack.pop()
        else:
            while stack and stack[-1] != "(" and PRECEDENCE[stack[-1]] >= PRECEDENCE[val]:
                out.append(("op", stack.pop()))
            stack.append(val)
    while stack:
        out.append(("op", stack.pop()))
    return out


def run_postfix(postfix, env):
    stack = []
    for kind, val in postfix:
        if kind == "num":
            stack.append(val)
        elif kind == "var":
            stack.append(env[val])
        else:
            y = stack.pop()
            x = stack.pop()
            if val == "+":
                stack.append(x + y)
            elif val == "-":
                stack.append(x - y)
            elif val == "*":
                stack.append(x * y)
            else:
                stack.append(x % y if y > 0 else x)
    return stack[0]


def build_formula(rng, depth):
    if depth == 0 or rng.random() < 0.2:
        return rng.choice(VARIABLES) if rng.random() < 0.6 else str(rng.randrange(1, 50))
    parts = []
    for _ in range(2):
        child = build_formula(rng, depth - 1)
        parts.append("(" + child + ")" if " " in child else child)
    return "%s %s %s" % (parts[0], rng.choice("+-*%"), parts[1])


def workload(scale):
    rng = random.Random(77)
    formulas = [build_formula(rng, 3) for _ in range(24)]
    total = 0
    for _ in range(2500 * scale):
        env = {name: rng.randrange(100) for name in VARIABLES}
        for text in formulas:
            total += run_postfix(to_postfix(tokenize(text)), env)
    return (total, formulas[0], formulas[-1])
