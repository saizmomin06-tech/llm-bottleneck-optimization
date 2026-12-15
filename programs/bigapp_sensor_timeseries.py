"""Sensor time-series feature builder: simulate channels, clean, window, standardise, correlate and summarise with NumPy."""
import hashlib

import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "every window is copied out of the series into a new array, the standardisation builds several full-size temporaries, the pairwise comparison materialises repeated copies of the whole matrix, and the feature table is grown by repeated concatenation"}

CHANNELS = 24
WINDOW = 256
STEP = 64


# ---------------------------------------------------------------- simulation
def simulate(n_samples, seed=21):
    rng = np.random.default_rng(seed)
    t = np.arange(n_samples, dtype=np.float64)
    data = np.empty((CHANNELS, n_samples), dtype=np.float64)
    for c in range(CHANNELS):
        freq = 0.002 + 0.0007 * c
        data[c] = np.sin(freq * t + c) + 0.3 * rng.standard_normal(n_samples)
    return data


def inject_dropouts(data, seed=22):
    rng = np.random.default_rng(seed)
    out = data.copy()
    for c in range(CHANNELS):
        start = int(rng.integers(0, data.shape[1] - 500))
        out[c, start:start + 200] = np.nan
    return out


# ---------------------------------------------------------------- cleaning
def fill_dropouts(data):
    out = data.copy()
    for c in range(CHANNELS):
        row = out[c]
        bad = np.isnan(row)
        if bad.any():
            good_idx = np.flatnonzero(~bad)
            row[bad] = np.interp(np.flatnonzero(bad), good_idx, row[good_idx])
    return out


def clip_outliers(data, limit=3.5):
    mean = data.mean(axis=1, keepdims=True)
    std = data.std(axis=1, keepdims=True)
    return np.clip(data, mean - limit * std, mean + limit * std)


# ---------------------------------------------------------------- windows
def make_windows(data):
    windows = []
    for start in range(0, data.shape[1] - WINDOW, STEP):
        windows.append(data[:, start:start + WINDOW].copy())
    return windows


def standardise_window(w):
    centred = w - w.mean(axis=1, keepdims=True)
    scaled = centred / (w.std(axis=1, keepdims=True) + 1e-9)
    shifted = scaled + 0.0
    return np.clip(shifted, -5.0, 5.0)


def window_energy(w):
    return float((w * w).sum())


# ---------------------------------------------------------------- correlations
def pair_distances(w):
    left = np.repeat(w[:, None, :], CHANNELS, axis=1)
    right = np.tile(w[None, :, :], (CHANNELS, 1, 1))
    diff = left - right
    return np.sqrt((diff * diff).sum(axis=2))


def closest_pair(dist):
    best = (1e18, 0, 0)
    for i in range(CHANNELS):
        for j in range(i + 1, CHANNELS):
            if dist[i, j] < best[0]:
                best = (float(dist[i, j]), i, j)
    return best


# ---------------------------------------------------------------- features
def window_features(w, dist):
    return np.array([window_energy(w), float(dist.mean()), float(dist.max()),
                     float(np.abs(w).max()), float(w[:, -1].sum())])


def build_table(windows):
    table = np.empty((0, 5), dtype=np.float64)
    pairs = []
    for w in windows:
        s = standardise_window(w)
        dist = pair_distances(s)
        table = np.concatenate([table, window_features(s, dist)[None, :]], axis=0)
        pairs.append(closest_pair(dist)[1:])
    return table, pairs


def summarise(table, pairs):
    counts = {}
    for p in pairs:
        counts[p] = counts.get(p, 0) + 1
    best = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    col = np.round(table.mean(axis=0), 4)
    return [float(x) for x in col], best


def digest(arr):
    return hashlib.sha256(np.ascontiguousarray(np.round(arr, 6)).tobytes()).hexdigest()[:12]


def workload(scale):
    data = simulate(45000 * scale)
    data = inject_dropouts(data)
    data = fill_dropouts(data)
    data = clip_outliers(data)
    windows = make_windows(data)
    table, pairs = build_table(windows)
    means, best = summarise(table, pairs)
    return digest(table), len(windows), means, best
