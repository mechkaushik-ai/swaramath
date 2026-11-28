"""audioFlux vs librosa on synthetic fixtures (SPEC.md Phase 2 gate).

Tolerances (set in Phase 2, see docs/PHASE0_VERSION_SPIKE.md):
- chroma: time-averaged profiles cosine >= 0.99; median per-frame cosine >= 0.95
- MFCC (librosa with htk=True, center=False): per-coefficient Pearson r >= 0.9 for coefficients
  0-5 (higher ones drift to r ~0.88). Scales differ (log vs dB), so values are not compared.
"""

import numpy as np
import pytest

pytest.importorskip("audioflux")
pytest.importorskip("librosa")

from swaramath.features import get_backend  # noqa: E402
from tests.fixtures import generate_synthetic as fx  # noqa: E402

SR = 44100


def signals():
    rng = np.random.default_rng(0)
    for name, contour in [("yaman", fx.yaman_phrase()), ("bhupali", fx.bhupali())]:
        y = fx.render_sine(contour, SR)
        yield name, y + 0.01 * rng.standard_normal(y.size).astype(np.float32)


def cosine(a, b, axis=None):
    return (a * b).sum(axis) / (np.linalg.norm(a, axis=axis) * np.linalg.norm(b, axis=axis))


@pytest.fixture(scope="module")
def backends():
    return get_backend("audioflux"), get_backend("librosa")


@pytest.mark.parametrize("name,y", list(signals()))
def test_chroma_parity(backends, name, y):
    af, lr = (b.chroma(y, SR) for b in backends)
    n = min(af.shape[1], lr.shape[1])
    af, lr = af[:, :n], lr[:, :n]
    assert abs(af.shape[1] - lr.shape[1]) <= 1
    assert cosine(af.mean(1), lr.mean(1)) >= 0.99
    assert np.median(cosine(af, lr, axis=0)) >= 0.95


@pytest.mark.parametrize("name,y", list(signals()))
def test_mfcc_parity(backends, name, y):
    af, lr = (b.mfcc(y, SR) for b in backends)
    assert af.shape == lr.shape
    r = [np.corrcoef(af[k], lr[k])[0, 1] for k in range(6)]
    assert min(r) >= 0.9, r


def test_auto_prefers_audioflux():
    assert get_backend("auto").name == "audioflux"
