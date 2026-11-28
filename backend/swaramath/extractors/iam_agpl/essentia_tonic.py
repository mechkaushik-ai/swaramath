"""Essentia TonicIndianArtMusic (Salamon et al.) as an alternative tonic source. AGPL."""

import numpy as np

from swaramath.extractors.iam_agpl import require


def estimate(y: np.ndarray, sr: int = 44100) -> float:
    """Tonic in Hz from a mono or (channels, samples) signal at 44.1 kHz."""
    require()
    import essentia.standard as es

    mono = np.asarray(y, dtype=np.float32)
    if mono.ndim > 1:
        mono = mono.mean(axis=0)
    return float(es.TonicIndianArtMusic(sampleRate=sr)(mono))
