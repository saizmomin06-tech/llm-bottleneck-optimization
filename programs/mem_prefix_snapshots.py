"""Evolve a board of counters step by step and report totals for a few chosen earlier steps."""
import random

META = {"label": "memory", "difficulty": "obvious", "cause": "a full copy of the 20,000-counter board is stored at every step although only every twentieth step is ever read"}

BOARD = 20_000


def advance(state, step):
    for j in range(40):
        idx = (step * 131 + j * 17) % len(state)
        state[idx] += (step + j) % 7 + 1


def run(steps):
    rnd = random.Random(6)
    state = [rnd.randrange(13) for _ in range(BOARD)]
    history = []
    for step in range(steps):
        advance(state, step)
        history.append(list(state))
    return history


def workload(scale):
    steps = 400 * scale
    history = run(steps)
    wanted = range(0, steps, 20)
    return [sum(history[k]) for k in wanted]
