"""Tonic-relative cents, the 22-shruti grid, pitch-class distributions and swara moments.

SPEC.md "Math engine": c = 1200 log2(f / f_sa), folded mod 1200, 120 bins of 10 cents.
Unvoiced frames are 0.0 Hz and are skipped everywhere.
"""

from fractions import Fraction
from typing import NamedTuple

import numpy as np
from scipy import stats
from scipy.ndimage import gaussian_filter1d

N_FINE_BINS = 120  # 10-cent bins


class Shruti(NamedTuple):
    index: int
    symbol: str
    name: str
    ratio: Fraction

    @property
    def cents(self) -> float:
        return 1200.0 * float(np.log2(float(self.ratio)))

    @property
    def anchor(self) -> int:
        """Nearest 12-TET semitone in cents."""
        return int(round(self.cents / 100.0)) * 100

    @property
    def delta(self) -> float:
        return self.cents - self.anchor


SHRUTIS: tuple[Shruti, ...] = tuple(
    Shruti(i, sym, name, Fraction(r))
    for i, (sym, name, r) in enumerate(
        [
            ("S", "Shadja (Chandovati)", "1/1"),
            ("r1", "Ati-komal Rishabh (Dayavati)", "256/243"),
            ("r2", "Komal Rishabh (Ranjani)", "16/15"),
            ("R1", "Shuddha Rishabh low (Ratika)", "10/9"),
            ("R2", "Shuddha Rishabh high (Raudri)", "9/8"),
            ("g1", "Ati-komal Gandhar (Krodha)", "32/27"),
            ("g2", "Komal Gandhar (Vajrika)", "6/5"),
            ("G1", "Shuddha Gandhar (Prasarini)", "5/4"),
            ("G2", "Tivra Gandhar (Priti)", "81/64"),
            ("m1", "Shuddha Madhyam (Marjani)", "4/3"),
            ("m2", "Ekashruti Madhyam (Kshiti)", "27/20"),
            ("M1", "Tivra Madhyam (Rakta)", "45/32"),
            ("M2", "Tivratara Madhyam (Sandipani)", "729/512"),
            ("P", "Pancham (Alapini)", "3/2"),
            ("d1", "Ati-komal Dhaivat (Madanti)", "128/81"),
            ("d2", "Komal Dhaivat (Rohini)", "8/5"),
            ("D1", "Shuddha Dhaivat low (Ramya)", "5/3"),
            ("D2", "Shuddha Dhaivat high (Ugra)", "27/16"),
            ("n1", "Ati-komal Nishad (Kshobhini)", "16/9"),
            ("n2", "Komal Nishad (Tivra)", "9/5"),
            ("N1", "Shuddha Nishad (Kumudvati)", "15/8"),
            ("N2", "Tivra Nishad (Manda)", "243/128"),
        ]
    )
)
SHRUTI_CENTS = np.array([s.cents for s in SHRUTIS])


def voiced_cents(pitch_hz: np.ndarray, sa_hz: float) -> np.ndarray:
    """Unfolded tonic-relative cents of voiced frames only (0.0 Hz frames are dropped)."""
    if sa_hz <= 0:
        raise ValueError("sa_hz must be positive")
    f = np.asarray(pitch_hz, dtype=float)
    f = f[f > 0]
    return 1200.0 * np.log2(f / sa_hz)


def fold(cents: np.ndarray) -> np.ndarray:
    return np.mod(cents, 1200.0)


def fine_bins(cents: np.ndarray) -> np.ndarray:
    """Cents to 10-cent bin indices 0..119 after folding."""
    return np.floor(fold(cents) / 10.0).astype(int) % N_FINE_BINS


def pitch_class(cents: np.ndarray) -> np.ndarray:
    """Nearest semitone 0..11."""
    return np.round(fold(cents) / 100.0).astype(int) % 12


def pcd_12(cents: np.ndarray) -> np.ndarray:
    """Fraction of voiced frames per pitch class. Empty input gives zeros."""
    counts = np.bincount(pitch_class(cents), minlength=12).astype(float)
    total = counts.sum()
    return counts / total if total else counts


def pcd_120(cents: np.ndarray) -> np.ndarray:
    counts = np.bincount(fine_bins(cents), minlength=N_FINE_BINS).astype(float)
    total = counts.sum()
    return counts / total if total else counts


def entropy_bits(p: np.ndarray) -> float:
    """Shannon entropy, base 2. Zero bins contribute 0; empty gives 0."""
    p = np.asarray(p, dtype=float)
    p = p[p > 0]
    return float(-(p * np.log2(p)).sum()) if p.size else 0.0


def active_pitch_classes(pcd: np.ndarray, threshold: float = 0.02) -> list[int]:
    """Pitch classes holding at least `threshold` of voiced time."""
    return [int(k) for k in np.flatnonzero(np.asarray(pcd) >= threshold)]


def shruti_weights(cents: np.ndarray) -> np.ndarray:
    """Share of voiced frames nearest (circularly) to each of the 22 shrutis."""
    c = fold(np.asarray(cents, dtype=float))
    if c.size == 0:
        return np.zeros(len(SHRUTIS))
    d = np.abs(c[:, None] - SHRUTI_CENTS[None, :])
    d = np.minimum(d, 1200.0 - d)
    counts = np.bincount(d.argmin(axis=1), minlength=len(SHRUTIS)).astype(float)
    return counts / counts.sum()


SWARA_WINDOW_CENTS = 50.0


def swara_moments(cents: np.ndarray, min_frames: int = 5) -> dict[int, dict[str, float]]:
    """Koduri-style moments per semitone k, from frames within +/-50 cents of k*100.

    peak: argmax of a 1-cent histogram smoothed with a Gaussian (sigma 5 cents).
    Semitones with fewer than `min_frames` frames are omitted.
    """
    c = fold(np.asarray(cents, dtype=float))
    out: dict[int, dict[str, float]] = {}
    for k in range(12):
        rel = (c - 100.0 * k + 600.0) % 1200.0 - 600.0  # signed circular offset from anchor
        x = rel[np.abs(rel) <= SWARA_WINDOW_CENTS]
        if x.size < min_frames:
            continue
        hist, edges = np.histogram(x, bins=101, range=(-50.5, 50.5))
        peak = float(edges[np.argmax(gaussian_filter1d(hist.astype(float), 5.0))] + 0.5)
        std = float(x.std())
        out[k] = {
            "peak": 100.0 * k + peak,
            "mean": 100.0 * k + float(x.mean()),
            "std": std,
            "skew": float(stats.skew(x)) if std > 0 else 0.0,
            "kurtosis": float(stats.kurtosis(x)) if std > 0 else 0.0,
        }
    return out
