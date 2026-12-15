"""Count how often each product category occurs per region in a large generated list of order labels."""
import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "the labels are expanded into a dense table with one column per category, so the table is far larger than the data and every region slice copies part of it"}

CLASSES = 64
REGIONS = 8


def make_labels(n, seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, CLASSES, size=n), rng.integers(0, REGIONS, size=n)


def counts_by_region(labels, regions):
    onehot = np.zeros((len(labels), CLASSES), dtype=np.float64)
    onehot[np.arange(len(labels)), labels] = 1.0
    return np.array([onehot[regions == r].sum(axis=0) for r in range(REGIONS)])


def workload(scale):
    labels, regions = make_labels(250_000 * scale, 31)
    counts = counts_by_region(labels, regions).astype(np.int64)
    return int(counts.sum()), int(counts.argmax()), int(counts[3, 5])
