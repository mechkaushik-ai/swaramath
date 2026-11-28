"""Gamaka and meend kinematics from an unfolded pitch contour.

Short unvoiced gaps (< 0.3 s) are linearly interpolated, the contour is lightly smoothed
(Gaussian, sigma 1 frame), then differentiated to velocity (cents/s) and curvature (cents/s^2).
Vibrato rate and depth come from an FFT of the detrended contour in the 2-10 Hz band.
"""

import numpy as np
from scipy.ndimage import gaussian_filter1d

MAX_GAP_S = 0.3
GLIDE_CENTS_PER_S = 150.0
VIBRATO_BAND_HZ = (2.0, 10.0)


def fill_short_gaps(cents: np.ndarray, voiced: np.ndarray, hop_s: float) -> np.ndarray:
    """Return a voiced mask with gaps shorter than MAX_GAP_S filled; `cents` is interpolated
    in place over those gaps."""
    voiced = voiced.copy()
    idx = np.flatnonzero(voiced)
    if idx.size < 2:
        return voiced
    max_gap = int(MAX_GAP_S / hop_s)
    for left, right in zip(idx[:-1], idx[1:], strict=True):
        if 1 < right - left <= max_gap:
            cents[left + 1 : right] = np.linspace(cents[left], cents[right], right - left + 1)[1:-1]
            voiced[left + 1 : right] = True
    return voiced


def kinematics(pitch_hz: np.ndarray, sa_hz: float, hop_s: float) -> dict[str, float]:
    """Glide fraction, velocity/curvature stats and vibrato rate/depth. Finite on any input."""
    f = np.asarray(pitch_hz, dtype=float)
    voiced = f > 0
    cents = np.zeros_like(f)
    cents[voiced] = 1200.0 * np.log2(f[voiced] / sa_hz)
    voiced = fill_short_gaps(cents, voiced, hop_s)
    out = {
        "glide_fraction": 0.0,
        "velocity_abs_mean": 0.0,
        "velocity_abs_max": 0.0,
        "curvature_abs_mean": 0.0,
        "vibrato_rate_hz": 0.0,
        "vibrato_depth_cents": 0.0,
    }
    if voiced.sum() < 3:
        return out
    # Kinematics over the longest voiced run keeps derivatives off the gap edges.
    edges = np.flatnonzero(np.diff(np.r_[0, voiced.astype(int), 0]))
    runs = edges.reshape(-1, 2)
    start, stop = max(runs, key=lambda r: r[1] - r[0])
    raw = cents[start:stop]
    seg = gaussian_filter1d(raw, 1.0, mode="nearest")
    if seg.size < 3:
        return out
    vel = np.gradient(seg, hop_s)
    curv = np.gradient(vel, hop_s)
    out["glide_fraction"] = float(np.mean(np.abs(vel) > GLIDE_CENTS_PER_S))
    out["velocity_abs_mean"] = float(np.abs(vel).mean())
    out["velocity_abs_max"] = float(np.abs(vel).max())
    out["curvature_abs_mean"] = float(np.abs(curv).mean())

    # Vibrato from the unsmoothed contour: sigma = 1 frame damps 5.5 Hz by ~14%.
    t = np.arange(raw.size)
    detrended = raw - np.polyval(np.polyfit(t, raw, 1), t)
    spec = np.abs(np.fft.rfft(detrended * np.hanning(raw.size)))
    freqs = np.fft.rfftfreq(raw.size, hop_s)
    band = (freqs >= VIBRATO_BAND_HZ[0]) & (freqs <= VIBRATO_BAND_HZ[1])
    if band.any() and spec[band].max() > 0:
        k = np.flatnonzero(band)[np.argmax(spec[band])]
        # Parabolic interpolation around the peak bin for sub-bin rate accuracy.
        if 0 < k < spec.size - 1:
            a, b, c = spec[k - 1], spec[k], spec[k + 1]
            denom = a - 2 * b + c
            shift = 0.5 * (a - c) / denom if denom else 0.0
        else:
            shift = 0.0
        out["vibrato_rate_hz"] = float((k + shift) * (freqs[1] - freqs[0]))
        out["vibrato_depth_cents"] = float(np.sqrt(2.0) * detrended.std())  # sine amplitude
    return out
