import numpy as np
import pytest

from swaramath.core.math import gamaka, markov, melakarta, rhythm_math, shruti, tdms
from tests.fixtures import generate_synthetic as fx

SA = fx.SA_HZ
HOP = fx.HOP_S


def pcd_of(contour):
    return shruti.pcd_12(shruti.voiced_cents(contour, SA))


# --- Phase 1 gate values (SPEC.md Roadmap) ---


def test_yaman_bitmask_is_2773():
    pcs = shruti.active_pitch_classes(pcd_of(fx.yaman_phrase()))
    assert melakarta.bitmask(pcs) == 2773


def test_yaman_entropy_is_2_7778_bits():
    assert shruti.entropy_bits(pcd_of(fx.yaman_phrase())) == pytest.approx(2.7778, abs=5e-5)


def test_bhupali_bitmask_661_and_pentatonic_entropy():
    p = pcd_of(fx.bhupali())
    assert melakarta.bitmask(shruti.active_pitch_classes(p)) == 661
    assert shruti.entropy_bits(p) <= np.log2(5) + 1e-9  # 2.32 bits
    # 11 equal notes, Sa three times (S, S', S): -(3/11 log2 3/11 + 4 * 2/11 log2 2/11)
    assert shruti.entropy_bits(p) == pytest.approx(2.2999, abs=5e-5)


def test_shruti_deltas_exact():
    # Delta vs 12-TET per shruti, SPEC.md / Plan B Section 3.1 table.
    expected = [0.00, -9.78, 11.73, -17.60, 3.91, -5.87, 15.64, -13.69, 7.82, -1.96, 19.55]
    expected += [-9.78, 11.73, 1.96, -7.82, 13.69, -15.64, 5.87, -3.91, 17.60, -11.73, 9.78]
    assert len(shruti.SHRUTIS) == 22
    assert [round(s.delta, 2) for s in shruti.SHRUTIS] == expected
    assert min(expected) == -17.60 and max(expected) == 19.55
    assert shruti.SHRUTIS[10].cents == pytest.approx(519.55, abs=0.005)


def test_tdms_sums_to_one():
    s = tdms.tdms(fx.yaman_phrase(), SA, HOP)
    assert s.shape == (120, 120)
    assert s.sum() == pytest.approx(1.0, abs=1e-12)
    assert (s >= 0).all()


# --- cents and distributions ---


def test_cents_folding_and_bins():
    c = shruti.voiced_cents(np.array([0.0, SA, SA * 2, SA * 1.5]), SA)
    assert c.size == 3  # unvoiced dropped
    assert shruti.fold(c)[1] == pytest.approx(0.0)
    assert shruti.fine_bins(np.array([701.96, 1199.0, -5.0])).tolist() == [70, 119, 119]


def test_entropy_ceiling():
    assert shruti.entropy_bits(np.full(12, 1 / 12)) == pytest.approx(np.log2(12))


def test_shruti_weights_pick_exact_shrutis():
    w = shruti.shruti_weights(shruti.voiced_cents(fx.yaman_phrase(), SA))
    assert w.sum() == pytest.approx(1.0)
    # Yaman fixture uses 9/8, 5/4, 45/32, 3/2, 5/3, 15/8 and Sa.
    assert set(np.flatnonzero(w)) == {0, 4, 7, 11, 13, 16, 20}


def test_swara_moments_for_steady_and_kampita_notes():
    steady = shruti.swara_moments(shruti.voiced_cents(fx.bhupali(), SA))
    assert steady[7]["std"] == pytest.approx(0.0, abs=1e-9)
    assert steady[7]["peak"] == pytest.approx(702, abs=1)
    # Centred on the anchor the +/-45 c oscillation fits inside the +/-50 c window.
    k = shruti.swara_moments(shruti.voiced_cents(fx.kampita(center_cents=400.0), SA))
    assert k[4]["std"] == pytest.approx(45 / np.sqrt(2), rel=0.03)
    assert k[4]["mean"] == pytest.approx(400.0, abs=1.0)
    # At G1 (386.31 c) the window clips the low side, but variance still marks it as kampita.
    g1 = shruti.swara_moments(shruti.voiced_cents(fx.kampita(), SA))
    assert g1[4]["std"] > 20


# --- Melakarta and Thaat ---


def test_72_unique_melakartas():
    masks = {m["mask"] for m in melakarta.MELAKARTAS.values()}
    assert len(masks) == 72
    assert all(len(m["scale"]) == 7 for m in melakarta.MELAKARTAS.values())


@pytest.mark.parametrize(
    "n,name,mask",
    [
        (65, "Mechakalyani", 2773),
        (29, "Dheerasankarabharanam", 2741),
        (15, "Mayamalavagowla", 2483),
    ],
)
def test_known_melakartas(n, name, mask):
    m = melakarta.MELAKARTAS[n]
    assert (m["name"], m["mask"]) == (name, mask)
    assert melakarta.melakarta_number(m["scale"]) == n


def test_thaats_match_their_melakarta_twins():
    for t in melakarta.THAATS.values():
        assert melakarta.MELAKARTAS[t["melakarta"]]["mask"] == t["mask"]


def test_bhupali_parent_scales():
    assert set(melakarta.compatible_thaats(661)) == {"Bilawal", "Kalyan", "Khamaj"}
    assert 65 in melakarta.compatible_melakartas(661)


def test_melakarta_out_of_range():
    with pytest.raises(ValueError):
        melakarta.melakarta_scale(73)


# --- Markov ---


def test_markov_rows_and_distances():
    pc = shruti.pitch_class(shruti.voiced_cents(fx.yaman_phrase(), SA))
    ev = markov.note_events(pc)
    assert ev.tolist() == [11, 2, 4, 6, 7, 4, 6, 9, 11, 0, 11, 9, 7, 6, 4, 2, 0]
    p = markov.transition_matrix(ev)
    assert np.allclose(p.sum(axis=1), 1.0)
    q = markov.transition_matrix(markov.note_events(
        shruti.pitch_class(shruti.voiced_cents(fx.bhupali(), SA))))  # fmt: skip
    assert markov.markov_distance(p, p) == pytest.approx(0.0, abs=1e-12)
    d = markov.markov_distance(p, q)
    assert 0 < d <= 1
    assert d == pytest.approx(markov.markov_distance(q, p))


def test_jsd_exact_values():
    assert markov.jsd([1, 0], [0, 1]) == pytest.approx(1.0)
    assert markov.jsd([1, 0], [0.5, 0.5]) == pytest.approx(0.3113, abs=5e-5)
    p = np.tile(np.eye(12)[0], (12, 1))
    q = np.tile(np.r_[0.5, 0.5, np.zeros(10)], (12, 1))
    assert markov.markov_distance(p, q) == pytest.approx(0.3113, abs=5e-5)


def test_note_events_drop_short_runs():
    assert markov.note_events(np.array([0, 0, 0, 5, 2, 2, 2, 0, 0, 0])).tolist() == [0, 2, 0]


# --- TDMS ---


def test_tdms_similarity_bounds():
    a = tdms.tdms(fx.yaman_phrase(), SA, HOP)
    b = tdms.tdms(fx.bhupali(), SA, HOP)
    assert tdms.tdms_similarity(a, a) == pytest.approx(1.0)
    assert 0 <= tdms.tdms_similarity(a, b) < 1


def test_tdms_wraps_circularly():
    s = tdms.tdms(np.full(200, SA), SA, HOP)  # all mass at bin (0, 0)
    assert s[119, 119] == pytest.approx(s[1, 1])


# --- Gamaka ---


def test_kampita_vibrato_rate_and_depth():
    k = gamaka.kinematics(fx.kampita(), SA, HOP)
    assert k["vibrato_rate_hz"] == pytest.approx(5.5, abs=0.15)
    assert k["vibrato_depth_cents"] == pytest.approx(45.0, rel=0.05)
    # Peak slope 2*pi*f*A, damped by sigma=1-frame smoothing and the central difference.
    w, h = 2 * np.pi * 5.5, HOP
    damped = w * 45 * np.exp(-((w * h) ** 2) / 2) * np.sin(w * h) / (w * h)
    assert k["velocity_abs_max"] == pytest.approx(damped, rel=0.02)
    assert k["glide_fraction"] > 0.5


def test_steady_note_has_no_glide():
    k = gamaka.kinematics(np.full(200, SA * 1.5), SA, HOP)
    assert k["glide_fraction"] == 0.0
    assert k["vibrato_depth_cents"] == pytest.approx(0.0, abs=1e-6)


def test_vibrato_depth_flat_near_band_edge():
    k = gamaka.kinematics(fx.kampita(depth_cents=20.0, rate_hz=2.0, duration_s=8.0), SA, HOP)
    assert k["vibrato_depth_cents"] == pytest.approx(20.0, rel=0.03)


def test_vibrato_ignores_note_steps():
    t = np.arange(250) * HOP
    cents = 10 * np.sin(2 * np.pi * 6.0 * t) + np.where(t > 2.0, 700.0, 0.0)
    k = gamaka.kinematics(SA * 2 ** (cents / 1200), SA, HOP)
    assert k["vibrato_rate_hz"] == pytest.approx(6.0, abs=0.2)
    assert k["vibrato_depth_cents"] == pytest.approx(10.0, rel=0.15)


def test_short_gaps_are_bridged():
    f = fx.kampita()
    f[50:55] = 0.0  # 80 ms dropout
    assert gamaka.kinematics(f, SA, HOP)["vibrato_rate_hz"] == pytest.approx(5.5, abs=0.15)


# --- Rhythm ---


def test_120_bpm_click():
    r = rhythm_math.rhythm_stats(fx.click_beats())
    assert r["bpm"] == pytest.approx(120.0, abs=1.0)
    assert r["drift_cv"] == pytest.approx(0.0, abs=1e-9)


def test_drift_and_meter():
    rng = np.random.default_rng(0)
    beats = fx.click_beats() + rng.normal(0, 0.01, 20)
    assert rhythm_math.rhythm_stats(beats)["drift_cv"] > 0
    b = fx.click_beats()
    assert rhythm_math.meter_estimate(b, b[::4]) == 4
    t, bpm = rhythm_math.local_tempo(b)
    assert np.allclose(bpm, 120.0)
    _, bpm_dup = rhythm_math.local_tempo(np.r_[b, b[:5]], window=1)
    assert np.isfinite(bpm_dup).all()


def test_invalid_tonic_or_hop_raises():
    with pytest.raises(ValueError):
        shruti.voiced_cents(np.array([100.0]), 0.0)
    with pytest.raises(ValueError):
        tdms.tdms(np.array([100.0]), SA, 0.0)
    with pytest.raises(ValueError):
        gamaka.kinematics(np.array([100.0]), -1.0, HOP)


# --- NaN safety: silence and short clips ---


@pytest.mark.parametrize("contour", [np.zeros(300), np.zeros(0), fx.bhupali()[:10]])
def test_no_nans_on_silence_and_short_clips(contour):
    c = shruti.voiced_cents(contour, SA)
    values = [
        shruti.pcd_12(c),
        shruti.pcd_120(c),
        [shruti.entropy_bits(shruti.pcd_12(c))],
        shruti.shruti_weights(c),
        markov.transition_matrix(markov.note_events(shruti.pitch_class(c))),
        tdms.tdms(contour, SA, HOP),
        list(gamaka.kinematics(contour, SA, HOP).values()),
        list(rhythm_math.rhythm_stats(np.zeros(0)).values()),
    ]
    for v in values:
        assert np.isfinite(np.asarray(v, dtype=float)).all()
    assert tdms.tdms(contour, SA, HOP).sum() == pytest.approx(1.0)
