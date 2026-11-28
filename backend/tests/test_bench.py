import numpy as np
import pytest

from swaramath.ml import tune
from swaramath.ml.raga_knn import features, normalise_name, topk_accuracy


def test_simplex_weights_sum_to_one_and_include_default():
    grid = list(tune.simplex(0.1))
    assert all(abs(sum(w) - 1) < 1e-9 and min(w) >= 0 for w in grid)
    assert (0.3, 0.3, 0.4, 0.0) in grid
    assert len(grid) == 286  # C(13, 3)


def test_best_weights_finds_the_informative_subscore():
    # only tdms_similarity separates truth from decoy; ties resolve towards the SPEC default
    cands = [
        {"name": "A", "pcd_cosine": 0.5, "markov_similarity": 0.5, "tdms_similarity": 0.9,
         "ml_probability": 0.0},
        {"name": "B", "pcd_cosine": 0.6, "markov_similarity": 0.6, "tdms_similarity": 0.1,
         "ml_probability": 0.0},
    ]  # fmt: skip
    w, acc = tune.best_weights([cands], ["A"], k=1)
    assert acc == 1.0 and w == (0.3, 0.3, 0.4, 0.0)
    assert tune.topk([cands], ["A"], (1.0, 0, 0, 0), k=1) == 0.0


def test_normalise_name_strips_diacritics():
    assert normalise_name("Kalyāṇi ") == normalise_name("kalyani") == "kalyani"


def test_features_finite_on_silence():
    x = features(np.zeros(12), np.zeros((120, 120)))
    assert x.shape == (12 + 900,) and np.isfinite(x).all()


def test_cents_error_is_octave_folded():
    from swaramath.ml.bench import cents_error

    assert cents_error(130.81, 261.63) < 0.5
    assert abs(cents_error(261.63 * 2 ** (7 / 12), 261.63) - 500) < 0.5
    assert cents_error(None, 261.63) == 600.0


def test_knn_roundtrip(tmp_path):
    pytest.importorskip("sklearn")
    from swaramath.ml.raga_knn import RagaKNN

    rng = np.random.default_rng(0)
    x = np.r_[rng.normal(0, 0.1, (5, 4)) + [1, 0, 0, 0], rng.normal(0, 0.1, (5, 4)) + [0, 1, 0, 0]]
    y = ["A"] * 5 + ["B"] * 5
    knn = RagaKNN(k=3).fit(x, y)
    probs = knn.proba(np.array([[1, 0, 0, 0], [0, 1, 0, 0]]))
    assert topk_accuracy(probs, ["A", "B"], 1) == 1.0
    knn.save(tmp_path / "knn.npz")
    again = RagaKNN.load(tmp_path / "knn.npz").proba(np.array([[1, 0, 0, 0]]))
    assert again[0] == probs[0]
    oof = knn.oof_proba(x, y, folds=5)
    assert len(oof) == 10 and topk_accuracy(oof, y, 1) == 1.0


def test_synthetic_benchmark_runs_and_scores_ragas():
    pytest.importorskip("sklearn")
    from swaramath.ml import bench

    out = bench.synthetic(n_per_raga=2, seed=1)
    assert out["n_songs"] == 2 * 54
    assert out["raga_top3_rules"] >= 0.8  # rendered catalog ragas must mostly rank themselves
    assert np.isclose(sum(out["tuned_weights"]), 1.0)


def test_saraga_mode_with_fake_corpus(monkeypatch):
    """Exercises the mirdata wiring (field names, raga filter, tonic scoring) without downloads."""
    pytest.importorskip("sklearn")
    import sys
    import types

    from swaramath.core.math import scoring
    from swaramath.ml import bench
    from tests.fixtures.generate_synthetic import SA_HZ

    rng = np.random.default_rng(0)
    tracks = {}
    for i, raga in enumerate(scoring.catalog()["ragas"][:4] * 4):
        hz = bench.synthetic_song(raga, SA_HZ, rng)
        pitch = types.SimpleNamespace(
            times=np.arange(len(hz)) * bench.HOP_S, frequencies=hz, voicing=(hz > 0).astype(float)
        )
        tracks[i] = types.SimpleNamespace(
            metadata={"raags": [{"common_name": raga["name"].lower()}]},
            pitch=pitch,
            tonic=SA_HZ,
            audio_path=None,
        )
    ds = types.SimpleNamespace(load_tracks=lambda: tracks)
    fake = types.SimpleNamespace(initialize=lambda name, data_home: ds)
    monkeypatch.setitem(sys.modules, "mirdata", fake)
    monkeypatch.setitem(sys.modules, "librosa", types.SimpleNamespace())
    out = bench.saraga("hindustani", "/nowhere", top_ragas=3)
    assert out["n_songs"] == 16 and out["n_ragas"] == 3 and out["n_raga_songs"] == 12
    assert 0 <= out["tonic_within_50c"] <= 1 and "melody_rpa" not in out
