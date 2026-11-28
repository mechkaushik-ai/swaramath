"""Phase 4 gate: 120 +/- 1 BPM on the click fixture, sections, instrument summaries."""

import sys
import types

import numpy as np
import pytest

from swaramath.analysis import rhythm_analysis, section_rollup
from swaramath.core.math import instrument_math, rhythm_math, structure
from tests.fixtures import generate_synthetic as fx


def test_click_fixture_120_bpm_with_librosa_fallback(tmp_path, monkeypatch):
    sf = pytest.importorskip("soundfile")
    pytest.importorskip("librosa")
    from swaramath.extractors import beat_this_rhythm

    monkeypatch.setitem(sys.modules, "beat_this.inference", None)  # force the fallback
    path = tmp_path / "clicks.wav"
    sf.write(path, fx.render_clicks(fx.click_beats(120.0, 20.0), 20.0), 44100)
    beats, downbeats, model = beat_this_rhythm.track(path)
    assert model.startswith("librosa")
    assert rhythm_math.rhythm_stats(beats)["bpm"] == pytest.approx(120.0, abs=1.0)
    assert downbeats.size == 0


def test_beat_this_path_is_used_when_installed(tmp_path, monkeypatch):
    sf = pytest.importorskip("soundfile")
    from swaramath.extractors import beat_this_rhythm

    calls = {}

    class FakeAudio2Beats:
        def __init__(self, checkpoint_path, device, dbn):
            calls["init"] = (checkpoint_path, device, dbn)

        def __call__(self, signal, sr):
            calls["sr"] = sr
            return fx.click_beats(120.0, 4.0), fx.click_beats(30.0, 4.0)

    mod = types.ModuleType("beat_this.inference")
    mod.Audio2Beats = FakeAudio2Beats
    monkeypatch.setitem(sys.modules, "beat_this", types.ModuleType("beat_this"))
    monkeypatch.setitem(sys.modules, "beat_this.inference", mod)
    monkeypatch.setattr("importlib.metadata.version", lambda name: "1.1.0")
    path = tmp_path / "x.wav"
    sf.write(path, np.zeros(44100, dtype=np.float32), 44100)
    beats, downbeats, model = beat_this_rhythm.track(path)
    assert calls == {"init": ("small0", "cpu", False), "sr": 44100}
    assert model == "beat-this 1.1.0 small0"
    assert rhythm_math.meter_estimate(beats, downbeats) == 4


def test_rhythm_analysis_fields():
    beats = fx.click_beats(120.0, 10.0)
    env = np.zeros(1000)
    env[25::50] = 1.0  # one onset every 50 frames of 10 ms = 2 per second
    out = rhythm_analysis(beats, beats[::4], {"mix": env}, 0.01, 10.0)
    assert out["bpm"] == pytest.approx(120.0) and out["drift_cv"] == pytest.approx(0.0, abs=1e-9)
    assert out["meter"] == 4 and len(out["beats"]) == 20
    assert out["onset_density"]["mix"] == pytest.approx(2.0)
    empty = rhythm_analysis(np.zeros(0), np.zeros(0), {"mix": np.zeros(10)}, 0.01, 0.0)
    assert empty["bpm"] == 0.0 and empty["onset_density"]["mix"] == 0.0


def _aba_features(seconds=(30, 30, 30), frame_s=0.5, seed=0):
    rng = np.random.default_rng(seed)
    protos = {"A": rng.random(24), "B": rng.random(24)}
    cols = []
    for label, s in zip("ABA", seconds, strict=True):
        n = int(s / frame_s)
        cols.append(protos[label][:, None] + 0.05 * rng.standard_normal((24, n)))
    return np.hstack(cols)


def test_sections_find_aba_boundaries_and_labels():
    secs = structure.sections(_aba_features(), 90.0)
    assert [s["label"] for s in secs] == ["A", "B", "A"]
    assert secs[1]["start"] == pytest.approx(30.0, abs=1.0)
    assert secs[2]["start"] == pytest.approx(60.0, abs=1.0)
    assert secs[0]["start"] == 0.0 and secs[-1]["end"] == 90.0


def test_sections_short_or_silent_input_is_one_section():
    assert structure.sections(np.zeros((24, 4)), 2.0) == [{"label": "A", "start": 0.0, "end": 2.0}]
    assert len(structure.sections(np.zeros((24, 200)), 100.0)) == 1


def test_pool_averages_blocks():
    f = np.arange(12, dtype=float).reshape(1, 12)
    assert structure.pool(f, 0.1, 0.4).tolist() == [[1.5, 5.5, 9.5]]


def test_instrument_summary_merges_windows_and_drops_inactive():
    starts = np.array([0.0, 5.0, 10.0, 20.0])
    probs = np.array([[0.9, 0.1], [0.8, 0.0], [0.1, 0.0], [0.7, 0.2]])
    out = instrument_math.summarize(starts, probs, ["tabla", "sitar"], 10.0, "test")
    assert [o["name"] for o in out] == ["tabla"]
    assert out[0]["active_intervals"] == [[0.0, 15.0], [20.0, 30.0]]
    assert out[0]["coverage"] == 0.75 and out[0]["mean_confidence"] == pytest.approx(0.8)


def test_instrument_windows_cover_clip():
    from swaramath.extractors.instruments_ast_clap import windows

    starts, chunks = windows(np.zeros(16000 * 25), 16000)
    assert starts.tolist() == [0.0, 5.0, 10.0, 15.0]
    assert all(len(c) == 160000 for c in chunks[:-1])
    starts, chunks = windows(np.zeros(16000 * 3), 16000)
    assert starts.tolist() == [0.0] and len(chunks[0]) == 48000


def test_section_rollup():
    secs = [{"label": "A", "start": 0.0, "end": 5.0}, {"label": "B", "start": 5.0, "end": 9.0}]
    pitch = fx.bhupali()  # 11 notes x 0.5 s
    inst = [{"name": "tabla", "active_intervals": [[6.0, 8.0]]}]
    out = section_rollup(secs, pitch, fx.SA_HZ, fx.click_beats(120.0, 9.0), inst)
    assert out[0]["bpm"] == pytest.approx(120.0) and out[0]["instruments"] == []
    assert out[1]["instruments"] == ["tabla"] and out[0]["dominant_swaras"][0] in (0, 2, 4, 7, 9)
    assert 0 < out[0]["entropy_bits"] <= np.log2(5) + 1e-9
    silent = section_rollup(secs, np.zeros(10), None, np.zeros(0), [])
    assert silent[0]["dominant_swaras"] == [] and silent[0]["bpm"] == 0.0


def test_labels_ignore_one_loud_feature_row():
    f = _aba_features()
    f[0] += 1000.0  # a large-offset row (like MFCC 1) must not decide the labels
    assert [s["label"] for s in structure.sections(f, 90.0)] == ["A", "B", "A"]
    assert structure.sections(np.zeros((24, 0)), 5.0) == [{"label": "A", "start": 0.0, "end": 5.0}]
