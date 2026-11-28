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


def test_beat_this_click_fixture_120_bpm(tmp_path):
    sf = pytest.importorskip("soundfile")
    pytest.importorskip("beat_this")
    from swaramath.core.math import rhythm_math
    from swaramath.extractors import beat_this_rhythm
    from tests.fixtures import generate_synthetic as fx

    path = tmp_path / "clicks.wav"
    sf.write(path, fx.render_clicks(fx.click_beats(120.0, 20.0), 20.0), 44100)
    beats, _, model = beat_this_rhythm.track(path)
    assert model.startswith("beat-this")
    assert rhythm_math.rhythm_stats(beats)["bpm"] == pytest.approx(120.0, abs=1.0)


def test_ast_clap_scores_every_label(tmp_path):
    sf = pytest.importorskip("soundfile")
    pytest.importorskip("transformers")
    import numpy as np

    from swaramath.extractors import instruments_ast_clap as inst
    from tests.fixtures import generate_synthetic as fx

    path = tmp_path / "tanpura.wav"
    sf.write(path, fx.tanpura(12.0), 44100)
    starts, probs, labels, _ = inst.classify(path)
    assert starts.tolist() == [0.0, 5.0] and probs.shape == (2, len(labels))
    assert np.isfinite(probs).all() and ((probs >= 0) & (probs <= 1)).all()
