"""Rearrange the axes of a generated 4D block of measurements several times and sample the result."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "every axis swap is followed by a full contiguous copy of the 64 MB block, although the later steps could work on the permuted view"}


def make_block(seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 100, size=(40, 50, 60, 70), dtype=np.int64)


def rotate_axes(block):
    return np.ascontiguousarray(np.transpose(block, (1, 2, 3, 0)))


def workload(scale):
    block = make_block(27)
    acc = 0
    for k in range(4 * scale):
        block = rotate_axes(block)
        acc += int(block[k % block.shape[0], 3, 4, ::3].sum())
    return acc, block.shape
