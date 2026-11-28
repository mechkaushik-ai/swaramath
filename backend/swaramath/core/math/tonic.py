"""Tonic (Sa) estimation: multi-pitch salience on the mix plus the lead-voice pitch histogram.

Pitch class (cents within the octave) comes from a folded harmonic-summation salience of the
median mix spectrum, where a drone (tanpura, shruti box) dominates; the vocal contour's folded
histogram is added so songs without a drone still get an answer. The octave is the highest
one not above the median voiced vocal pitch, since the singer's Sa sits at the bottom of the
main register. Candidates 2 and 3 are the fourth/fifth rotations: what Sa would be if the
primary peak were really Pa or Ma (SPEC.md "Tonic locks onto Pa or Ma").
"""

import numpy as np
from scipy.ndimage import gaussian_filter1d

REF_HZ = 55.0  # cents origin for the folded axis
N_FFT = 8192
HOP = 4096
SALIENCE_FMIN, SALIENCE_FMAX = 60.0, 1000.0
N_HARMONICS = 8
HARMONIC_DECAY = 0.8
TONIC_FMIN, TONIC_FMAX = 100.0, 370.0
SMOOTH_CENTS = 5.0
VOCAL_WEIGHT = 0.5
SNAP_CENTS = 30
OCTAVE_SLACK = 50 / 1200  # a tonic a few cents above the median still counts as below
DRONE_STATIONARITY = 0.15  # measured: bare melody 0.01, tanpura at -12 dB 0.18, at 0 dB 0.46
ROTATIONS = (("primary", 0), ("primary_as_pa", -700), ("primary_as_ma", -500))


def median_spectrum(y: np.ndarray) -> tuple[np.ndarray, float]:
    """Median magnitude spectrum over frames (stationary drones stay, moving melody fades),
    and stationarity = median energy / mean energy in [0, 1] (high when a drone is present)."""
    y = np.asarray(y, dtype=float)
    if y.ndim > 1:
        y = y.mean(axis=0)
    if y.size < N_FFT:
        y = np.pad(y, (0, N_FFT - y.size))
    frames = np.lib.stride_tricks.sliding_window_view(y, N_FFT)[::HOP]
    mags = np.abs(np.fft.rfft(frames * np.hanning(N_FFT), axis=1))
    med, mean = np.median(mags, axis=0), mags.mean(axis=0)
    return med, float(med.sum() / mean.sum()) if mean.sum() > 0 else 0.0


def salience_folded(y: np.ndarray, sr: int) -> np.ndarray:
    """1200-bin (1 cent) harmonic-sum salience folded onto one octave.

    Peak height = min(1, stationarity / DRONE_STATIONARITY): a drone, even a quiet one, outweighs
    the vocal histogram (which loses lead notes that sit on drone partials), while a mix without
    a drone barely moves the estimate.
    """
    mag, stationarity = median_spectrum(y)
    freqs = np.fft.rfftfreq(N_FFT, 1.0 / sr)
    lo, hi = (1200 * np.log2(f / REF_HZ) for f in (SALIENCE_FMIN, SALIENCE_FMAX))
    cents = np.arange(lo, hi)
    f0 = REF_HZ * 2.0 ** (cents / 1200.0)
    sal = np.zeros_like(f0)
    for h in range(1, N_HARMONICS + 1):
        sal += HARMONIC_DECAY ** (h - 1) * np.interp(h * f0, freqs, mag, right=0.0)
    bins = np.mod(np.round(cents), 1200).astype(int)
    folded = np.bincount(bins, weights=sal, minlength=1200)
    weight = min(1.0, stationarity / DRONE_STATIONARITY)
    return _normalise(gaussian_filter1d(folded, SMOOTH_CENTS, mode="wrap")) * weight


def vocal_folded(pitch_hz: np.ndarray) -> np.ndarray:
    """1200-bin folded histogram of voiced frames (0.0 Hz skipped), max-normalised."""
    f = np.asarray(pitch_hz, dtype=float)
    f = f[f > 0]
    if f.size == 0:
        return np.zeros(1200)
    bins = np.mod(np.round(1200 * np.log2(f / REF_HZ)), 1200).astype(int)
    hist = np.bincount(bins, minlength=1200).astype(float)
    return _normalise(gaussian_filter1d(hist, SMOOTH_CENTS, mode="wrap"))


def _normalise(x: np.ndarray) -> np.ndarray:
    m = x.max()
    return x / m if m > 0 else x


def place_octave(cents: float, pitch_hz: np.ndarray) -> float:
    """Folded cents to Hz: the highest octave not above the median voiced pitch, in range."""
    base = REF_HZ * 2.0 ** (cents / 1200.0)  # 55..110 Hz
    f = np.asarray(pitch_hz, dtype=float)
    f = f[f > 0]
    ceiling = float(np.median(f)) if f.size else TONIC_FMAX
    ceiling = min(max(ceiling, TONIC_FMIN), TONIC_FMAX)
    hz = base * 2.0 ** np.floor(np.log2(ceiling / base) + OCTAVE_SLACK)
    while hz < TONIC_FMIN:
        hz *= 2.0
    return float(hz)


def _peak(score: np.ndarray, around: int, width: int) -> float:
    """Argmax within +/-width cents of `around`, refined by parabolic interpolation (circular)."""
    idx = np.arange(around - width, around + width + 1) % 1200
    k = int(idx[np.argmax(score[idx])])
    a, b, c = score[(k - 1) % 1200], score[k], score[(k + 1) % 1200]
    denom = a - 2 * b + c
    return float(k + (0.5 * (a - c) / denom if denom else 0.0)) % 1200


def estimate(pitch_hz: np.ndarray, salience: np.ndarray | None = None) -> list[dict]:
    """Top-3 tonic candidates [{hz, confidence, rotation}], best first.

    `salience` is salience_folded() of the mix, or None. No voiced frames and no salience: [].
    """
    score = vocal_folded(pitch_hz) * VOCAL_WEIGHT
    if salience is not None:
        score = score + salience
    if not score.any():
        return []
    primary = _peak(score, int(np.argmax(score)), 1)
    found = []
    for name, shift in ROTATIONS:
        c = primary if shift == 0 else _peak(score, int(round(primary + shift)), SNAP_CENTS)
        weight = float(np.interp(c, np.arange(1201), np.r_[score, score[0]]))
        found.append((name, place_octave(c, pitch_hz), weight))
    total = sum(w for _, _, w in found) or 1.0
    return [
        {"hz": round(hz, 2), "confidence": round(w / total, 3), "rotation": name}
        for name, hz, w in found
    ]
