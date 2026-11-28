"""Phase 3 gate: synthetic tonic within +/-2 Hz, Yaman in top 3, scoring sub-scores."""

import numpy as np
import pytest

from swaramath.analysis import tonal_analysis
from swaramath.core.math import scoring, tonic
from tests.fixtures import generate_synthetic as fx

SR = 44100


@pytest.mark.parametrize("sa", [130.0, 146.83, 220.0, fx.SA_HZ])
@pytest.mark.parametrize("phrase", [fx.bhupali, fx.yaman_phrase])
def test_tonic_with_drone_within_2hz(phrase, sa):
    contour = phrase() * sa / fx.SA_HZ
    mix = fx.with_tanpura(contour, sa)
    cands = tonic.estimate(contour, tonic.salience_folded(mix, SR))
    assert abs(cands[0]["hz"] - sa) <= 2.0
    assert [c["rotation"] for c in cands] == ["primary", "primary_as_pa", "primary_as_ma"]
    assert sum(c["confidence"] for c in cands) == pytest.approx(1.0, abs=0.01)


def test_rotations_are_a_fifth_and_fourth_below():
    contour = fx.bhupali()
    cands = tonic.estimate(contour, tonic.salience_folded(fx.with_tanpura(contour), SR))
    for c, cents in zip(cands[1:], (-700, -500), strict=True):
        got = 1200 * np.log2(c["hz"] / cands[0]["hz"]) % 1200
        assert got == pytest.approx(cents % 1200, abs=35)


def test_vocal_only_bhupali_finds_sa():
    assert abs(tonic.estimate(fx.bhupali())[0]["hz"] - fx.SA_HZ) <= 2.0


def test_mix_without_drone_barely_moves_estimate():
    contour = fx.bhupali()
    sal = tonic.salience_folded(fx.render_sine(contour), SR)
    assert sal.max() < 0.1  # stationarity weight
    assert abs(tonic.estimate(contour, sal)[0]["hz"] - fx.SA_HZ) <= 2.0


def test_silence_and_short_clip_are_finite():
    assert tonic.estimate(np.zeros(100)) == []
    assert np.isfinite(tonic.salience_folded(np.zeros(1000), SR)).all()
    report, surface = tonal_analysis(np.zeros(100))
    assert report["tonic"]["hz"] is None and surface.sum() == pytest.approx(1.0)
    report, _ = tonal_analysis(np.full(50, fx.SA_HZ))  # 0.8 s
    assert abs(report["tonic"]["hz"] - fx.SA_HZ) <= 2.0
    assert report["active_semitones"] == [0]


@pytest.mark.parametrize(("phrase", "raga"), [(fx.yaman_phrase, "Yaman"), (fx.bhupali, "Bhupali")])
def test_raga_in_top3_with_all_subscores(phrase, raga):
    report, _ = tonal_analysis(phrase(), tonic_hz=fx.SA_HZ)
    ranks = report["scale_candidates"]["ragas"]
    assert raga in [r["name"] for r in ranks[:3]]
    for r in ranks:
        subs = [r[k] for k in ("pcd_cosine", "markov_similarity", "tdms_similarity")]
        assert all(0.0 <= s <= 1.0 for s in subs) and r["ml_probability"] == 0.0
        assert r["score"] == pytest.approx(
            sum(w * s for w, s in zip(scoring.WEIGHTS, [*subs, 0.0], strict=True)), abs=1e-3
        )
    assert [r["score"] for r in ranks] == sorted([r["score"] for r in ranks], reverse=True)


def test_yaman_report_fields():
    report, _ = tonal_analysis(fx.yaman_phrase(), tonic_hz=fx.SA_HZ)
    assert report["bitmask"] == 2773 and report["tonic"]["source"] == "override"
    assert "Kalyan" in report["scale_candidates"]["thaats"]
    assert 65 in report["scale_candidates"]["melakartas"]
    assert len(report["shruti_22_weights"]) == 22
    assert np.allclose(np.sum(report["markov_12x12"], axis=1), 1.0, atol=1e-3)


def test_candidates_filtered_by_bitmask_with_fallback():
    every_note = np.full((12, 12), 1 / 12)
    flat = np.full(12, 1 / 12)
    surface = np.full((120, 120), 1 / 120**2)
    ranks = scoring.rank_ragas(flat, every_note, surface, 4095, top=100)
    assert len(ranks) == len(scoring.catalog()["ragas"])  # chromatic song: nothing contains it
    ranks = scoring.rank_ragas(flat, every_note, surface, 661, top=100)
    names = {r["name"] for r in ranks}
    assert "Bhupali" in names and "Bhairavi" not in names


def test_tonic_override_rejects_nonpositive():
    with pytest.raises(ValueError):
        tonal_analysis(fx.bhupali(), tonic_hz=0.0)


def test_report_shape_is_the_same_for_silence():
    voiced, _ = tonal_analysis(fx.bhupali())
    silent, _ = tonal_analysis(np.zeros(100))
    assert silent.keys() == voiced.keys()
    assert silent["scale_candidates"].keys() == voiced["scale_candidates"].keys()
    assert silent["gamaka_profile"].keys() == voiced["gamaka_profile"].keys()


def test_quiet_drone_saturates_salience_weight():
    lead = fx.render_sine(fx.bhupali())
    mix = lead + 0.25 * fx.tanpura(lead.size / SR + 0.1)[: lead.size]  # drone about -12 dB
    assert tonic.salience_folded(mix, SR).max() == pytest.approx(1.0)
