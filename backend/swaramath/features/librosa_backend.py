import librosa
import numpy as np

from swaramath.features import HOP, N_FFT, N_MFCC


class LibrosaBackend:
    name = "librosa"
    version = librosa.__version__

    def chroma(self, y: np.ndarray, sr: int, hop: int = HOP) -> np.ndarray:
        return librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop)

    def mfcc(self, y: np.ndarray, sr: int, hop: int = HOP, n_mfcc: int = N_MFCC) -> np.ndarray:
        # center=False and the HTK mel scale match audioFlux framing and filters.
        return librosa.feature.mfcc(
            y=y,
            sr=sr,
            n_mfcc=n_mfcc,
            hop_length=hop,
            n_fft=N_FFT,
            n_mels=128,
            center=False,
            htk=True,
        )
