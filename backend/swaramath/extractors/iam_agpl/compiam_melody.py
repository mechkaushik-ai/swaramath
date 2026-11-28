"""compIAM FTANet-Carnatic vocal melody as an alternative to SwiftF0. AGPL."""

from pathlib import Path

import numpy as np

from swaramath.extractors.iam_agpl import require


def track(audio_path: Path, hop_s: float = 0.016) -> np.ndarray:
    """pitch_hz resampled onto a hop_s grid; unvoiced 0.0 Hz."""
    require()
    import compiam

    model = compiam.load_model("melody:ftanet-carnatic")
    out = np.asarray(model.predict(str(audio_path)))  # columns: time_s, f0_hz
    t, f = out[:, 0], np.nan_to_num(out[:, 1], nan=0.0)
    grid = np.arange(0.0, t[-1] + hop_s / 2, hop_s)
    idx = np.clip(np.searchsorted(t, grid), 0, len(f) - 1)
    return np.where(f[idx] > 0, f[idx], 0.0)
