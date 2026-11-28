"""Time-Delayed Melody Surface (Gulati et al.).

120x120 counts of (bin at t, bin at t + tau) over voiced frame pairs, raised to alpha,
circularly Gaussian-smoothed (wrap mod 120), then L1-normalised to sum to 1.0.
"""

import numpy as np
from scipy.ndimage import gaussian_filter

from swaramath.core.math.markov import jsd
from swaramath.core.math.shruti import N_FINE_BINS, fine_bins

TAU_S = 0.3
ALPHA = 0.75
SIGMA_BINS = 2.0


def tdms(
    pitch_hz: np.ndarray,
    sa_hz: float,
    hop_s: float,
    tau_s: float = TAU_S,
    alpha: float = ALPHA,
    sigma: float = SIGMA_BINS,
) -> np.ndarray:
    """Frame-level contour (0.0 Hz = unvoiced) to a 120x120 surface summing to 1.0.

    With no voiced pair at the lag (silence, clip shorter than tau) the surface is uniform.
    """
    if sa_hz <= 0 or hop_s <= 0:
        raise ValueError("sa_hz and hop_s must be positive")
    f = np.asarray(pitch_hz, dtype=float)
    lag = max(1, int(round(tau_s / hop_s)))
    surface = np.zeros((N_FINE_BINS, N_FINE_BINS))
    if f.size > lag:
        a, b = f[:-lag], f[lag:]
        both = (a > 0) & (b > 0)
        if both.any():
            ba = fine_bins(1200.0 * np.log2(a[both] / sa_hz))
            bb = fine_bins(1200.0 * np.log2(b[both] / sa_hz))
            np.add.at(surface, (ba, bb), 1.0)
    if surface.sum() == 0:
        return np.full((N_FINE_BINS, N_FINE_BINS), 1.0 / N_FINE_BINS**2)
    surface = gaussian_filter(surface**alpha, sigma=sigma, mode="wrap")
    return surface / surface.sum()


def tdms_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """1 - JSD between two surfaces, in [0, 1]."""
    return 1.0 - jsd(a, b)
