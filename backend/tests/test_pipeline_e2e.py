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
