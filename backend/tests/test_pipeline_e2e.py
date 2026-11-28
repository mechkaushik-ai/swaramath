"""Real Demucs on a synthetic song. Needs the separation extra and model weights (network)."""

import pytest

pytestmark = pytest.mark.slow


def test_demucs_writes_four_stems_matching_duration(tmp_path):
    sf = pytest.importorskip("soundfile")
    pytest.importorskip("demucs")
    from swaramath import pipeline
    from swaramath.extractors import demucs_sep
    from tests.fixtures import generate_synthetic as fx

    song = tmp_path / "bhupali.wav"
    sf.write(song, fx.render_sine(fx.bhupali()), 44100)
    report = pipeline.run(song, tmp_path / "cache")
    stems = demucs_sep.stem_paths(pipeline.Path(report["metadata"]["stems_dir"]))
    assert all(p.exists() for p in stems.values())
    mix = tmp_path / "cache" / report["metadata"]["song_id"] / "mix.flac"
    pipeline.check_stems(mix, stems)


def test_swiftf0_tracks_sine_with_zero_for_silence(tmp_path):
    sf = pytest.importorskip("soundfile")
    pytest.importorskip("swift_f0")
    import numpy as np

    from swaramath.extractors import swiftf0_pitch
    from tests.fixtures import generate_synthetic as fx

    contour = np.r_[np.zeros(60), fx.bhupali(), np.zeros(60)]
    path = tmp_path / "bhupali.wav"
    sf.write(path, fx.render_sine(contour), 44100)
    pitch, conf = swiftf0_pitch.track(path)
    assert np.isfinite(pitch).all() and np.isfinite(conf).all()
    assert (pitch[:40] == 0.0).all()
    voiced = pitch[pitch > 0]
    assert voiced.size > 0.8 * fx.bhupali().size
    from swaramath.core.math import tonic

    assert abs(tonic.estimate(pitch)[0]["hz"] - fx.SA_HZ) <= 2.0
