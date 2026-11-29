import shutil
import time
from importlib.util import find_spec

import numpy as np
import pytest

sf = pytest.importorskip("soundfile")
pytest.importorskip("librosa")
if shutil.which("ffmpeg") is None:
    pytest.skip("ffmpeg not installed", allow_module_level=True)

from swaramath import pipeline  # noqa: E402
from swaramath.cli import main  # noqa: E402
from swaramath.extractors import demucs_sep  # noqa: E402
from tests.fixtures import generate_synthetic as fx  # noqa: E402


@pytest.fixture
def song(tmp_path):
    path = tmp_path / "yaman.wav"
    sf.write(path, fx.with_tanpura(fx.yaman_phrase()), 44100)
    return path


def fake_tracker(audio_path):
    """Stands in for SwiftF0: the fixture's exact contour."""
    contour = fx.yaman_phrase()
    return contour, np.ones_like(contour)


def fake_classifier(audio_path):
    """Stands in for AST + CLAP: tanpura in every window."""
    return np.array([0.0, 5.0]), np.array([[0.9, 0.1], [0.8, 0.2]]), ["tanpura", "tabla"], "fake"


@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    monkeypatch.setattr(pipeline, "default_tracker", lambda: fake_tracker)
    monkeypatch.setattr(pipeline, "default_classifier", lambda: fake_classifier)


def fake_separator(calls, trim_s=0.0):
    """Stands in for Demucs: copies the mix into four stems and counts invocations."""

    def separate(mix, stems_dir):
        paths = demucs_sep.stem_paths(stems_dir)
        if all(p.exists() for p in paths.values()):
            return paths
        calls.append(mix)
        y, sr = sf.read(mix)
        y = y[: len(y) - int(trim_s * sr)]
        stems_dir.mkdir(parents=True, exist_ok=True)
        for p in paths.values():
            sf.write(p, y, sr)
        return paths

    return separate


def test_ingest_decodes_to_44k_stereo_and_cache_hits_fast(song, tmp_path):
    cache = tmp_path / "cache"
    song_dir = pipeline.ingest(song, cache)
    info = sf.info(song_dir / "mix.flac")
    assert (info.samplerate, info.channels) == (44100, 2)
    assert song_dir.name == pipeline.song_id(song) and len(song_dir.name) == 16
    t0 = time.perf_counter()
    assert pipeline.ingest(song, cache) == song_dir
    assert time.perf_counter() - t0 < 0.05  # Phase 2 gate: cache hit < 50 ms


def test_run_separates_once_and_writes_features(song, tmp_path):
    cache, calls = tmp_path / "cache", []
    report = pipeline.run(song, cache, separator=fake_separator(calls), backend="librosa")
    pipeline.run(song, cache, separator=fake_separator(calls), backend="librosa")
    assert len(calls) == 1  # Demucs never runs twice per file
    feats = np.load(report["artifacts"]["features"])
    for signal in ("mix", *demucs_sep.STEMS):
        assert feats[f"{signal}_chroma"].shape[0] == 12
        assert np.isfinite(feats[f"{signal}_mfcc"]).all()
    assert report["provenance"]["feature_backend"].startswith("librosa")
    expected_s = len(fx.render_sine(fx.yaman_phrase())) / 44100
    assert report["metadata"]["duration_s"] == pytest.approx(expected_s, abs=0.001)


def test_stem_duration_mismatch_is_rejected(song, tmp_path):
    with pytest.raises(ValueError, match="stem"):
        pipeline.run(song, tmp_path / "c", separator=fake_separator([], trim_s=1.0))


def test_purge_one_and_all(song, tmp_path):
    cache = tmp_path / "cache"
    sid = pipeline.ingest(song, cache).name
    (cache / "other").mkdir()
    assert pipeline.purge(cache, "../" + tmp_path.name) == []  # never escapes the cache root
    assert pipeline.purge(cache, sid) == [sid]
    assert pipeline.purge(cache) == ["other"]
    assert list(cache.iterdir()) == []


def test_cli_analyze_no_cache(song, tmp_path):
    out = tmp_path / "report.json"
    cache = tmp_path / "cache"
    args = ["analyze", str(song), "-o", str(out), "--cache-dir", str(cache)]
    assert main([*args, "--no-separate", "--no-cache", "--backend", "librosa"]) == 0
    assert out.exists()
    assert [p.name for p in cache.iterdir()] == ["swaramath.duckdb"]  # audio and arrays gone


def test_run_writes_tonal_analysis_and_tonic_override_skips_models(song, tmp_path):
    cache = tmp_path / "cache"
    report = pipeline.run(song, cache, separator=fake_separator([]), backend="librosa")
    tonal = report["tonal_analysis"]
    if find_spec("pydantic"):
        from swaramath.report import SongAnalysisReport

        SongAnalysisReport.model_validate(report)  # schema 1.0.0 contract
    assert abs(tonal["tonic"]["hz"] - fx.SA_HZ) <= 2.0
    assert "Yaman" in [r["name"] for r in tonal["scale_candidates"]["ragas"][:3]]
    assert report["provenance"]["pitch"] == "fake_tracker"
    assert report["provenance"]["instruments"] == "fake"
    assert [i["name"] for i in report["instruments"]] == ["tanpura"]
    secs = report["sections"]
    assert secs[0]["start"] == 0.0 and secs[-1]["end"] == report["metadata"]["duration_s"]
    assert "tanpura" in secs[0]["instruments"]
    assert set(report["rhythm_analysis"]["onset_density"]) == {"mix", *demucs_sep.STEMS}
    song_dir = cache / report["metadata"]["song_id"]
    for stem in pipeline.DISPLAY_STEMS:  # graph contours; the boom re-run below proves caching
        assert np.load(song_dir / f"pitch_{stem}.npy").ndim == 1

    def boom(*_):
        raise AssertionError("a model ran during rescore")

    pipeline.run(song, cache, separator=fake_separator([]), pitch_tracker=boom)  # cache hit
    sid = report["metadata"]["song_id"]
    t0 = time.perf_counter()
    over = pipeline.rescore(sid, 196.0, cache)  # Pa as Sa
    assert time.perf_counter() - t0 < 0.1  # SPEC: override < 100 ms
    assert over["tonal_analysis"]["tonic"] == {"hz": 196.0, "confidence": 1.0, "source": "override"}
    assert over["tonal_analysis"]["bitmask"] != tonal["bitmask"]
    assert over["sections"][0]["dominant_swaras"] != secs[0]["dominant_swaras"]
    assert pipeline.rescore(sid, None, cache)["tonal_analysis"]["tonic"] == tonal["tonic"]
    with pytest.raises(FileNotFoundError):
        pipeline.rescore("../" + tmp_path.name, None, cache)


def test_cli_rescore(song, tmp_path, capsys):
    cache = tmp_path / "cache"
    sid = pipeline.run(song, cache, separate=False, backend="librosa")["metadata"]["song_id"]
    capsys.readouterr()
    assert main(["rescore", sid, "--tonic", "261.63", "--cache-dir", str(cache)]) == 0
    assert '"source": "override"' in capsys.readouterr().out


def test_features_recomputed_when_signals_or_backend_change(song, tmp_path):
    cache = tmp_path / "cache"
    pipeline.run(song, cache, separate=False, backend="librosa")
    report = pipeline.run(song, cache, separator=fake_separator([]), backend="librosa")
    assert set(report["rhythm_analysis"]["onset_density"]) == {"mix", *demucs_sep.STEMS}
    sid = report["metadata"]["song_id"]
    assert "librosa" in (cache / sid / "features.json").read_text()
