"""No-model fallback lead pitch: librosa pYIN at 16 kHz, hop 256 = 16 ms (same grid as SwiftF0).

Used only when the pitch extra (SwiftF0) is not installed. Unvoiced frames are 0.0 Hz.
"""

from pathlib import Path

import numpy as np

SR = 16000
HOP = 256
FMIN, FMAX = 65.0, 1050.0


def track(audio_path: Path) -> tuple[np.ndarray, np.ndarray]:
    import librosa
    import soundfile as sf

    y, sr = sf.read(str(audio_path), dtype="float32", always_2d=True)
    y = librosa.resample(y.mean(axis=1), orig_sr=sr, target_sr=SR)
    f0, voiced, prob = librosa.pyin(
        y, fmin=FMIN, fmax=FMAX, sr=SR, frame_length=1024, hop_length=HOP, center=False
    )
    return np.where(voiced & np.isfinite(f0), f0, 0.0), np.nan_to_num(prob)


def model_version() -> str:
    import librosa

    return f"librosa-pyin {librosa.__version__}"
