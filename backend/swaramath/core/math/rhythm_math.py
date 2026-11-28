"""Tempo statistics from beat timestamps and onset counts."""

import numpy as np


def rhythm_stats(beats_s: np.ndarray) -> dict[str, float]:
    """Median BPM, tempo drift (coefficient of variation of inter-beat intervals).

    Fewer than 2 beats gives zeros.
    """
    b = np.sort(np.asarray(beats_s, dtype=float))
    ibi = np.diff(b)
    ibi = ibi[ibi > 0]
    if ibi.size == 0:
        return {"bpm": 0.0, "drift_cv": 0.0, "n_beats": float(b.size)}
    return {
        "bpm": float(60.0 / np.median(ibi)),
        "drift_cv": float(ibi.std() / ibi.mean()),
        "n_beats": float(b.size),
    }


def local_tempo(beats_s: np.ndarray, window: int = 8) -> tuple[np.ndarray, np.ndarray]:
    """(times, bpm) using the median IBI over a sliding window of beats."""
    b = np.unique(np.asarray(beats_s, dtype=float))  # sorted, duplicate beats dropped
    ibi = np.diff(b)
    if ibi.size == 0:
        return np.zeros(0), np.zeros(0)
    w = max(1, min(window, ibi.size))
    bpm = np.array([60.0 / np.median(ibi[i : i + w]) for i in range(ibi.size - w + 1)])
    times = b[: bpm.size] + 0.5 * (b[w : w + bpm.size] - b[: bpm.size])
    return times, bpm


def meter_estimate(beats_s: np.ndarray, downbeats_s: np.ndarray) -> int:
    """Beats per cycle: median count of beats between consecutive downbeats (0 if unknown)."""
    b = np.sort(np.asarray(beats_s, dtype=float))
    d = np.sort(np.asarray(downbeats_s, dtype=float))
    if d.size < 2 or b.size == 0:
        return 0
    counts = [np.sum((b >= d[i] - 1e-6) & (b < d[i + 1] - 1e-6)) for i in range(d.size - 1)]
    return int(np.median(counts))


def onset_density(onsets_s: np.ndarray, duration_s: float) -> float:
    """Onsets per second."""
    return float(len(onsets_s) / duration_s) if duration_s > 0 else 0.0


def onset_times(envelope: np.ndarray, frame_s: float, delta: float = 0.1) -> np.ndarray:
    """Onset times (s) from an onset-strength envelope: peaks above median + delta * range."""
    from scipy.signal import find_peaks

    env = np.asarray(envelope, dtype=float)
    if env.size < 3 or env.max() == env.min():
        return np.zeros(0)
    height = np.median(env) + delta * (env.max() - env.min())
    peaks, _ = find_peaks(env, height=height, distance=max(1, int(0.05 / frame_s)))
    return peaks * frame_s
