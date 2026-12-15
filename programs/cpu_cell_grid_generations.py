"""Advance a seeded wrap-around grid of cells through several generations of a neighbour-count rule."""
import random

META = {"label": "cpu", "difficulty": "obvious", "cause": "pure-Python per-cell neighbour counting with modulo arithmetic and nested loops instead of whole-grid array operations"}

OFFSETS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def make_grid(rows, cols, seed):
    rng = random.Random(seed)
    return [[1 if rng.random() < 0.35 else 0 for _ in range(cols)] for _ in range(rows)]


def live_neighbours(grid, r, c):
    rows = len(grid)
    cols = len(grid[0])
    count = 0
    for dr, dc in OFFSETS:
        count += grid[(r + dr) % rows][(c + dc) % cols]
    return count


def next_generation(grid):
    result = []
    for r in range(len(grid)):
        row = []
        for c in range(len(grid[0])):
            n = live_neighbours(grid, r, c)
            row.append(1 if n == 3 or (grid[r][c] == 1 and n == 2) else 0)
        result.append(row)
    return result


def row_populations(grid):
    return [sum(row) for row in grid]


def workload(scale):
    grid = make_grid(64, 64, 12)
    history = 0
    for generation in range(90 * scale):
        grid = next_generation(grid)
        populations = row_populations(grid)
        history = (history * 31 + sum(populations) * (generation + 1)) % 1000000007
    weighted = sum((r * 64 + c + 1) * grid[r][c] for r in range(64) for c in range(64))
    return (history, weighted, sum(row_populations(grid)))
