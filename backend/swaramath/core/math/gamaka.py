"""Gamaka and meend kinematics from an unfolded pitch contour.

Short unvoiced gaps (< 0.3 s) are linearly interpolated, the contour is lightly smoothed
(Gaussian, sigma 1 frame), then differentiated to velocity (cents/s) and curvature (cents/s^2).
Vibrato: on the longest stable-note segment (split at jumps > 80 cents/frame), a zero-phase
1.5 Hz Butterworth high-pass removes slow meend, then the FFT peak in the 2-10 Hz band gives
rate and sine amplitude (depth).
"""

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, sosfiltfilt, sosfreqz

MAX_GAP_S = 0.3
GLIDE_CENTS_PER_S = 150.0
VIBRATO_BAND_HZ = (2.0, 10.0)
HIGHPASS_HZ = 1.5
NOTE_JUMP_CENTS = 80.0  # per frame; above any 2-10 Hz vibrato at 16 ms hop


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
    if sa_hz <= 0 or hop_s <= 0:
        raise ValueError("sa_hz and hop_s must be positive")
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

    # Vibrato from the unsmoothed contour (sigma = 1 frame damps 5.5 Hz by ~14%).
    cuts = np.flatnonzero(np.abs(np.diff(raw)) > NOTE_JUMP_CENTS) + 1
    pieces = np.split(raw, cuts)
    stable = max(pieces, key=len)
    nyquist = 0.5 / hop_s
    if stable.size > 27 and HIGHPASS_HZ < nyquist:  # sosfiltfilt needs > 3 * filter length
        sos = butter(4, HIGHPASS_HZ / nyquist, btype="highpass", output="sos")
        resid = sosfiltfilt(sos, stable - stable.mean())
    else:
        sos = None
        resid = stable - stable.mean()
    window = np.hanning(stable.size)
    spec = np.abs(np.fft.rfft(resid * window))
    freqs = np.fft.rfftfreq(stable.size, hop_s)
    band = (freqs >= VIBRATO_BAND_HZ[0]) & (freqs <= VIBRATO_BAND_HZ[1])
    if band.any() and window.sum() > 0 and spec[band].max() > 1e-9:
        k = np.flatnonzero(band)[np.argmax(spec[band])]
        # Parabolic interpolation around the peak bin for sub-bin rate and amplitude.
        shift, peak = 0.0, spec[k]
        if 0 < k < spec.size - 1:
            a, b, c = spec[k - 1], spec[k], spec[k + 1]
            denom = a - 2 * b + c
            if denom:
                shift = 0.5 * (a - c) / denom
                peak = b - 0.25 * (a - c) * shift
        rate = float((k + shift) * (freqs[1] - freqs[0]))
        # Undo the zero-phase filter gain |H(f)|^2 at the peak (~8% loss near 2 Hz).
        gain = (
            abs(sosfreqz(sos, worN=[rate], fs=1.0 / hop_s)[1][0]) ** 2 if sos is not None else 1.0
        )
        out["vibrato_rate_hz"] = rate
        out["vibrato_depth_cents"] = float(2.0 * peak / window.sum() / gain)  # sine amplitude
    return out
