"""Track a board of counters over many steps, keep its history, and count matching pairs in the final board."""
import random

META = {"label": "mixed", "difficulty": "subtle", "cause": "a full copy of the 8,000-counter board is kept at every step (memory growth) and equal pairs are then counted with a quadratic nested loop (CPU)"}

BOARD = 8_000


def advance(state, step):
    for j in range(30):
        idx = (step * 97 + j * 31) % len(state)
        state[idx] = (state[idx] + step + j) % 211


def run(steps, seed):
    rnd = random.Random(seed)
    state = [rnd.randrange(211) for _ in range(BOARD)]
    history = []
    for step in range(steps):
        advance(state, step)
        history.append(list(state))
    return history


def equal_pairs(board):
    count = 0
    for i in range(len(board)):
        for j in range(i + 1, len(board)):
            if board[i] == board[j]:
                count += 1
    return count


def workload(scale):
    history = run(600 * scale, 18)
    return equal_pairs(history[-1][:1500]), sum(history[len(history) // 2])
