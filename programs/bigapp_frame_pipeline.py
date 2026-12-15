"""Sensor-frame pipeline: generate frames, calibrate, denoise, detect edges, tile and summarise with NumPy."""
import hashlib

import numpy as np

META = {"label": "memory", "difficulty": "subtle", "cause": "the calibration builds several full-size float64 copies per frame, the batch is grown by repeated concatenation, and the gain map is tiled to full frame size before every multiply, so the run is dominated by allocating and copying large arrays"}

H, W = 1400, 1400


# ---------------------------------------------------------------- generation
def make_frame(index, seed=3):
    rng = np.random.default_rng(seed * 1000 + index)
    base = rng.integers(0, 4000, size=(H, W), dtype=np.int32)
    ramp = np.linspace(0, 200, W, dtype=np.int32)
    return base + ramp[None, :]


def make_gain_row(seed=4):
    rng = np.random.default_rng(seed)
    return (0.9 + 0.2 * rng.random(W)).astype(np.float64)


def make_dark(seed=9):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 60, size=(H, W), dtype=np.int32)


# ---------------------------------------------------------------- calibration
def calibrate(frame, dark, gain_row):
    step1 = frame.astype(np.float64)
    step2 = step1 - dark.astype(np.float64)
    gain_map = np.tile(gain_row, (H, 1))
    step3 = step2 * gain_map
    step4 = step3 + 0.0
    step5 = np.clip(step4, 0.0, 4095.0)
    return step5


def to_counts(cal):
    return np.rint(cal).astype(np.int32)


# ---------------------------------------------------------------- denoise and edges
def box_blur(counts):
    padded = np.pad(counts, 1, mode="edge")
    total = np.zeros_like(counts, dtype=np.int64)
    for dy in range(3):
        for dx in range(3):
            total += padded[dy:dy + H, dx:dx + W]
    return (total // 9).astype(np.int32)


def edge_strength(img):
    gx = np.abs(img[:, 1:] - img[:, :-1])
    gy = np.abs(img[1:, :] - img[:-1, :])
    return int(gx.sum()), int(gy.sum())


def threshold_fraction(img, level):
    return int((img > level).sum())


# ---------------------------------------------------------------- batching and summaries
def stack_batch(frames):
    batch = np.empty((0, H, W), dtype=np.int32)
    for f in frames:
        batch = np.concatenate([batch, f[None, :, :]], axis=0)
    return batch


def temporal_mean(batch):
    return batch.sum(axis=0, dtype=np.int64) // batch.shape[0]


def column_profile(img):
    return img.sum(axis=0, dtype=np.int64)


def histogram(img, bins=16):
    hist, _ = np.histogram(img, bins=bins, range=(0, 4096))
    return [int(x) for x in hist]


def hot_pixels(img, level=4000):
    ys, xs = np.nonzero(img > level)
    return len(ys), int(ys.sum() + xs.sum())


def digest_array(arr):
    return hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()[:12]


def workload(scale):
    n_frames = 8 * scale
    dark = make_dark()
    gain_row = make_gain_row()
    counts = []
    edges = [0, 0]
    hot = [0, 0]
    over = 0
    for i in range(n_frames):
        frame = make_frame(i)
        cal = calibrate(frame, dark, gain_row)
        c = to_counts(cal)
        blurred = box_blur(c)
        gx, gy = edge_strength(blurred)
        edges[0] += gx
        edges[1] += gy
        over += threshold_fraction(blurred, 2000)
        n, s = hot_pixels(c)
        hot[0] += n
        hot[1] += s
        counts.append(blurred)
    batch = stack_batch(counts)
    mean = temporal_mean(batch)
    prof = column_profile(mean)
    return digest_array(mean), edges, over, hot, histogram(mean), int(prof[:8].sum())
