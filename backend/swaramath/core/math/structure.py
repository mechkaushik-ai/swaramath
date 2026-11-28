"""Song sections from cached features: Foote checkerboard novelty on a self-similarity matrix.

This is the MSAF "foote" method in plain NumPy/SciPy (ADR 0002). Segments are labelled
A, B, C... by greedy matching of their mean feature vectors (cosine >= LABEL_COSINE).
"""

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks

FRAME_S = 0.5  # features are pooled to this grid so the SSM stays small
KERNEL_S = 8.0
MIN_SECTION_S = 8.0
LABEL_COSINE = 0.9


def pool(features: np.ndarray, frame_s_in: float, frame_s: float = FRAME_S) -> np.ndarray:
    """(d, n) frames to (d, m) by averaging blocks of round(frame_s / frame_s_in) frames."""
    f = np.asarray(features, dtype=float)
    k = max(1, int(round(frame_s / frame_s_in)))
    m = f.shape[1] // k
    if m == 0:
        return f.mean(axis=1, keepdims=True) if f.shape[1] else np.zeros((f.shape[0], 0))
    return f[:, : m * k].reshape(f.shape[0], m, k).mean(axis=2)


def _unit(f: np.ndarray) -> np.ndarray:
    f = f - f.mean(axis=1, keepdims=True)
    n = np.linalg.norm(f, axis=0, keepdims=True)
    return f / np.where(n > 0, n, 1.0)


def novelty(features: np.ndarray, frame_s: float = FRAME_S, kernel_s: float = KERNEL_S):
    """Novelty per pooled frame from a Gaussian-tapered checkerboard kernel, max-normalised."""
    f = _unit(np.asarray(features, dtype=float))
    n = f.shape[1]
    half = max(1, int(round(kernel_s / frame_s / 2)))
    if n < 2 * half + 1:
        return np.zeros(n)
    ssm = f.T @ f
    x = np.arange(-half, half + 1)
    taper = np.exp(-0.5 * (x / (0.5 * half)) ** 2)
    kernel = np.outer(taper, taper) * np.outer(np.sign(x), np.sign(x))
    padded = np.pad(ssm, half, mode="edge")
    w = 2 * half + 1
    out = np.array([np.sum(padded[i : i + w, i : i + w] * kernel) for i in range(n)])
    out = np.maximum(out, 0.0)
    return out / out.max() if out.max() > 0 else out


def sections(
    features: np.ndarray, duration_s: float, frame_s: float = FRAME_S, min_s: float = MIN_SECTION_S
) -> list[dict]:
    """[{label, start, end}] covering 0..duration_s. Short or flat input gives one section."""
    if np.ndim(features) != 2 or np.shape(features)[1] == 0:
        return [{"label": "A", "start": 0.0, "end": round(float(duration_s), 3)}]
    nov = novelty(features, frame_s)
    bounds = [0.0]
    if nov.size:
        smooth = uniform_filter1d(nov, 3)
        peaks, _ = find_peaks(smooth, height=0.3, distance=max(1, int(min_s / frame_s)))
        bounds += [p * frame_s for p in peaks if min_s <= p * frame_s <= duration_s - min_s]
    bounds.append(float(duration_s))
    f = np.asarray(features, dtype=float)
    # z-score each feature row so loud MFCC rows do not swamp chroma when labelling
    f = (f - f.mean(axis=1, keepdims=True)) / np.where(
        f.std(axis=1, keepdims=True) > 0, f.std(axis=1, keepdims=True), 1.0
    )
    out, protos = [], []
    for start, end in zip(bounds[:-1], bounds[1:], strict=True):
        a = int(start / frame_s)
        seg = f[:, a : max(a + 1, int(end / frame_s))]
        mean = seg.mean(axis=1) if seg.size else np.zeros(f.shape[0])
        label = None
        for name, proto in protos:
            denom = np.linalg.norm(mean) * np.linalg.norm(proto)
            if denom and mean @ proto / denom >= LABEL_COSINE:
                label = name
                break
        if label is None:
            label = chr(ord("A") + len(protos) % 26)
            protos.append((label, mean))
        out.append({"label": label, "start": round(start, 3), "end": round(end, 3)})
    return out
