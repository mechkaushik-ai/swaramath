import warnings

import numpy as np

with warnings.catch_warnings():
    warnings.simplefilter("ignore", SyntaxWarning)  # audioFlux 0.1.9 docstrings on Python 3.12
    import audioflux as af

from swaramath.features import HOP, N_FFT, N_MFCC


class AudioFluxBackend:
    name = "audioflux"
    version = af.__version__

    def chroma(self, y: np.ndarray, sr: int, hop: int = HOP) -> np.ndarray:
        return np.asarray(
            af.chroma_cqt(np.ascontiguousarray(y, np.float32), samplate=sr, slide_length=hop)
        )

    def mfcc(self, y: np.ndarray, sr: int, hop: int = HOP, n_mfcc: int = N_MFCC) -> np.ndarray:
        out = af.mfcc(
            np.ascontiguousarray(y, np.float32),
            cc_num=n_mfcc,
            samplate=sr,
            slide_length=hop,
            radix2_exp=int(np.log2(N_FFT)),
        )
        return np.asarray(out[0])  # (mfcc, mel energies)
