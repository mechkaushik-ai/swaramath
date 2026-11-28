"""Stage 2 lead pitch: SwiftF0 (ONNX, MIT) at a 16 ms hop. Lazy import (pitch extra).

Frames below the voicing threshold are stored as 0.0 Hz, never NaN (DSP invariants).
"""

from pathlib import Path

import numpy as np

FMIN, FMAX = 46.875, 2093.75  # SwiftF0's trained range
VOICING_THRESHOLD = 0.5  # SwiftF0 is calibrated so >= 0.5 means voiced


def track(audio_path: Path, threshold: float = VOICING_THRESHOLD) -> tuple[np.ndarray, np.ndarray]:
    """Return (pitch_hz, confidence) per 16 ms frame."""
    import soundfile as sf
    from swift_f0 import SwiftF0

    y, sr = sf.read(str(audio_path), dtype="float32", always_2d=True)
    result = SwiftF0().detect(y.mean(axis=1), sr, FMIN, FMAX)
    conf = np.nan_to_num(result.confidence, nan=0.0)
    pitch = np.where((conf >= threshold) & np.isfinite(result.pitch_hz), result.pitch_hz, 0.0)
    return pitch, conf


def model_version() -> str:
    from importlib.metadata import version

    return f"swift-f0 {version('swift-f0')}"
