"""Deterministic synthetic fixtures (SPEC.md Phase 1).

Each fixture is a frame-level pitch contour at the SwiftF0 hop (16 ms, 0.0 Hz = unvoiced) and
can be rendered to audio with `render_sine`. Run as a script to write WAVs for listening:

    uv run python -m tests.fixtures.generate_synthetic out_dir/
"""

import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

SA_HZ = 261.63
HOP_S = 0.016
NOTE_S = 0.5  # 120 BPM, one note per beat

# Just-intonation ratios by swara name (shuddha/tivra as used in the fixtures).
JI = {
    "S": Fraction(1),
    "R": Fraction(9, 8),
    "G": Fraction(5, 4),
    "M2": Fraction(45, 32),
    "P": Fraction(3, 2),
    "D": Fraction(5, 3),
    "N": Fraction(15, 8),
    "S'": Fraction(2),
}
BHUPALI = ["S", "R", "G", "P", "D", "S'", "D", "P", "G", "R", "S"]
YAMAN_PHRASE = "N R G M2 P G M2 D N S' N D P M2 G R S".split()


def notes_contour(swaras: list[str], sa_hz: float = SA_HZ, note_s: float = NOTE_S) -> np.ndarray:
    frames = int(round(note_s / HOP_S))
    return np.concatenate([np.full(frames, sa_hz * float(JI[s])) for s in swaras])


def bhupali() -> np.ndarray:
    return notes_contour(BHUPALI)


def yaman_phrase() -> np.ndarray:
    return notes_contour(YAMAN_PHRASE)


def kampita(
    center_cents: float = 386.31,
    depth_cents: float = 45.0,
    rate_hz: float = 5.5,
    duration_s: float = 4.0,
    sa_hz: float = SA_HZ,
) -> np.ndarray:
    t = np.arange(int(round(duration_s / HOP_S))) * HOP_S
    cents = center_cents + depth_cents * np.sin(2 * np.pi * rate_hz * t)
    return sa_hz * 2.0 ** (cents / 1200.0)


def click_beats(bpm: float = 120.0, duration_s: float = 10.0) -> np.ndarray:
    return np.arange(0.0, duration_s, 60.0 / bpm)


def render_sine(contour_hz: np.ndarray, sr: int = 44100) -> np.ndarray:
    """Phase-continuous sine following the contour; unvoiced frames are silent."""
    f = np.repeat(np.asarray(contour_hz, dtype=float), int(round(HOP_S * sr)))
    phase = 2 * np.pi * np.cumsum(f) / sr
    return (0.5 * np.sin(phase) * (f > 0)).astype(np.float32)


def tanpura(duration_s: float, sa_hz: float = SA_HZ, sr: int = 44100) -> np.ndarray:
    """Steady drone of mandra Pa, Sa, Sa, mandra Sa with 8 decaying harmonics (Phase 3 tonic)."""
    t = np.arange(int(duration_s * sr)) / sr
    y = np.zeros_like(t)
    for f in (sa_hz * 0.75, sa_hz, sa_hz, sa_hz / 2):
        for h in range(1, 9):
            y += 0.05 * 0.6 ** (h - 1) * np.sin(2 * np.pi * f * h * t)
    return y.astype(np.float32)


def with_tanpura(contour_hz: np.ndarray, sa_hz: float = SA_HZ, sr: int = 44100) -> np.ndarray:
    """Sine lead over a tanpura drone at the same Sa."""
    lead = render_sine(contour_hz, sr)
    return lead + tanpura(lead.size / sr, sa_hz, sr)[: lead.size]


def render_clicks(beats_s: np.ndarray, duration_s: float, sr: int = 44100) -> np.ndarray:
    y = np.zeros(int(duration_s * sr), dtype=np.float32)
    burst = np.hanning(441).astype(np.float32)  # 10 ms
    for b in beats_s:
        i = int(b * sr)
        y[i : i + burst.size] = burst[: max(0, y.size - i)]
    return y


def main(out_dir: str) -> None:
    from scipy.io import wavfile

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, contour in [
        ("bhupali", bhupali()),
        ("yaman", yaman_phrase()),
        ("kampita", kampita()),
    ]:
        wavfile.write(out / f"{name}.wav", 44100, render_sine(contour))
    wavfile.write(out / "click_120.wav", 44100, render_clicks(click_beats(), 10.0))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "fixtures_out")
