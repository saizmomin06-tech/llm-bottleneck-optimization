"""Compute the total of each generated sequence, where one sequence in the batch is much longer than the others."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "all sequences are padded to the length of the longest one in a dense table, so the table is mostly padding"}


def make_sequences(count, seed):
    rng = np.random.default_rng(seed)
    seqs = [rng.integers(1, 100, size=int(rng.integers(5, 60))) for _ in range(count)]
    seqs[count // 2] = rng.integers(1, 100, size=4000)
    return seqs


def totals(seqs):
    longest = max(len(s) for s in seqs)
    table = np.zeros((len(seqs), longest), dtype=np.int64)
    for i, s in enumerate(seqs):
        table[i, :len(s)] = s
    return table.sum(axis=1)


def workload(scale):
    seqs = make_sequences(6000 * scale, 37)
    t = totals(seqs)
    return int(t.sum()), int(t.max()), int(t[7])
