"""FeatureBackend: one interface, audioFlux by default, librosa as reference and fallback.

Both backends return frame-aligned, uncentered features (frame i starts at sample i * hop) so
they can be swapped and compared by tests/test_feature_parity.py. Beat tracking never uses this.
"""

from typing import Protocol

import numpy as np

HOP = 1024  # 23.2 ms at 44.1 kHz
N_FFT = 4096
N_MFCC = 13


class FeatureBackend(Protocol):
    name: str
    version: str

    def chroma(self, y: np.ndarray, sr: int, hop: int = HOP) -> np.ndarray:
        """(12, frames) CQT chroma."""
        ...

    def mfcc(self, y: np.ndarray, sr: int, hop: int = HOP, n_mfcc: int = N_MFCC) -> np.ndarray:
        """(n_mfcc, frames) MFCC."""
        ...


def get_backend(name: str = "auto") -> FeatureBackend:
    """'audioflux', 'librosa', or 'auto' (audioFlux when importable, else librosa)."""
    if name in ("auto", "audioflux"):
        try:
            from swaramath.features.audioflux_backend import AudioFluxBackend

            return AudioFluxBackend()
        except ImportError:
            if name == "audioflux":
                raise
    if name in ("auto", "librosa"):
        from swaramath.features.librosa_backend import LibrosaBackend

        return LibrosaBackend()
    raise ValueError(f"unknown feature backend {name!r}")


def extract(y: np.ndarray, sr: int, backend: FeatureBackend) -> dict[str, np.ndarray]:
    """Mono features for one signal: chroma, mfcc, and a librosa onset envelope."""
    import librosa

    mono = np.asarray(y, dtype=np.float32)
    if mono.ndim == 2:
        mono = mono.mean(axis=0)
    chroma = backend.chroma(mono, sr)
    mfcc = backend.mfcc(mono, sr)
    onset = librosa.onset.onset_strength(y=mono, sr=sr, hop_length=HOP, center=False)
    n = min(chroma.shape[1], mfcc.shape[1], onset.shape[0])
    return {"chroma": chroma[:, :n], "mfcc": mfcc[:, :n], "onset_env": onset[:n]}
