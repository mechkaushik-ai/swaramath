"""12x12 first-order Markov transitions over note events, and Jensen-Shannon distances.

D(P, Q) = mean over 12 rows of JSD(P_i || Q_i), base 2, so 0 <= D <= 1.
Rows with no outgoing transitions are uniform (1/12) so every row is a distribution.
"""

import numpy as np

UNIFORM_ROW = np.full(12, 1.0 / 12.0)


def note_events(pitch_classes: np.ndarray, min_frames: int = 3) -> np.ndarray:
    """Collapse a frame-level pitch-class sequence into note events.

    Runs shorter than `min_frames` (e.g. 3 x 16 ms = 48 ms, near the shruti perception limit)
    are treated as transitions and dropped; repeats after dropping are merged.
    """
    pc = np.asarray(pitch_classes, dtype=int)
    if pc.size == 0:
        return pc
    change = np.flatnonzero(np.diff(pc)) + 1
    starts = np.r_[0, change]
    lengths = np.diff(np.r_[starts, pc.size])
    kept = pc[starts][lengths >= min_frames]
    if kept.size == 0:
        return kept
    return kept[np.r_[True, kept[1:] != kept[:-1]]]


def transition_matrix(events: np.ndarray) -> np.ndarray:
    """Row-normalised 12x12 counts of event k -> event k+1."""
    ev = np.asarray(events, dtype=int)
    counts = np.zeros((12, 12))
    if ev.size >= 2:
        np.add.at(counts, (ev[:-1], ev[1:]), 1.0)
    sums = counts.sum(axis=1, keepdims=True)
    return np.where(sums > 0, counts / np.where(sums > 0, sums, 1.0), UNIFORM_ROW)


def jsd(p: np.ndarray, q: np.ndarray) -> float:
    """Jensen-Shannon divergence, base 2, in [0, 1]. Inputs are normalised first."""
    p = np.asarray(p, dtype=float).ravel()
    q = np.asarray(q, dtype=float).ravel()
    p = p / p.sum() if p.sum() > 0 else np.full_like(p, 1.0 / p.size)
    q = q / q.sum() if q.sum() > 0 else np.full_like(q, 1.0 / q.size)
    m = 0.5 * (p + q)

    def kl(a: np.ndarray) -> float:
        nz = a > 0
        return float((a[nz] * np.log2(a[nz] / m[nz])).sum())

    return float(np.clip(0.5 * kl(p) + 0.5 * kl(q), 0.0, 1.0))


def markov_distance(p_mat: np.ndarray, q_mat: np.ndarray) -> float:
    return float(np.mean([jsd(p_mat[i], q_mat[i]) for i in range(12)]))
