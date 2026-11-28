"""Stage 3: cached arrays to tonal, rhythm and section analysis. Pure maths, no models.

A tonic override calls this again with `tonic_hz`; nothing upstream re-runs.
"""

import numpy as np

from swaramath.core.math import gamaka, markov, melakarta, rhythm_math, scoring, shruti, tdms, tonic

HOP_S = 0.016  # SwiftF0


def tonal_analysis(
    pitch_hz: np.ndarray,
    salience: np.ndarray | None = None,
    tonic_hz: float | None = None,
    hop_s: float = HOP_S,
) -> tuple[dict, np.ndarray]:
    """Return (tonal_analysis dict, TDMS surface). Finite on silence (tonic None, empty ranks)."""
    candidates = tonic.estimate(pitch_hz, salience)
    if tonic_hz is not None:
        if tonic_hz <= 0:
            raise ValueError("tonic_hz must be positive")
        sa, conf, source = float(tonic_hz), 1.0, "override"
    elif candidates:
        sa, conf, source = candidates[0]["hz"], candidates[0]["confidence"], "estimated"
    else:
        sa, conf, source = None, 0.0, "none"

    out = {
        "tonic": {"hz": sa, "confidence": conf, "source": source},
        "tonic_candidates": candidates,
    }
    if sa is None:  # same keys as a voiced song, so the report shape never depends on input
        empty = np.full((shruti.N_FINE_BINS,) * 2, 1.0 / shruti.N_FINE_BINS**2)
        return out | {
            "bitmask": 0,
            "active_semitones": [],
            "entropy_bits": 0.0,
            "pcd_12": [0.0] * 12,
            "shruti_22_weights": [0.0] * len(shruti.SHRUTIS),
            "swara_moments": {},
            "markov_12x12": np.full((12, 12), 1 / 12).round(5).tolist(),
            "gamaka_profile": gamaka.kinematics(np.zeros(1), 1.0, hop_s),
            "scale_candidates": {"melakartas": [], "thaats": [], "ragas": []},
        }, empty

    cents = shruti.voiced_cents(pitch_hz, sa)
    pcd = shruti.pcd_12(cents)
    active = shruti.active_pitch_classes(pcd)
    mask = melakarta.bitmask(active)
    voiced_pc = shruti.pitch_class(cents)
    trans = markov.transition_matrix(markov.note_events(voiced_pc))
    surface = tdms.tdms(pitch_hz, sa, hop_s)
    out |= {
        "bitmask": mask,
        "active_semitones": active,
        "entropy_bits": round(shruti.entropy_bits(pcd), 4),
        "pcd_12": np.round(pcd, 5).tolist(),
        "shruti_22_weights": np.round(shruti.shruti_weights(cents), 5).tolist(),
        "swara_moments": shruti.swara_moments(cents),
        "markov_12x12": np.round(trans, 5).tolist(),
        "gamaka_profile": gamaka.kinematics(pitch_hz, sa, hop_s),
        "scale_candidates": {
            "melakartas": melakarta.compatible_melakartas(mask),
            "thaats": melakarta.compatible_thaats(mask),
            "ragas": scoring.rank_ragas(pcd, trans, surface, mask),
        },
    }
    return out, surface


def rhythm_analysis(
    beats_s: np.ndarray,
    downbeats_s: np.ndarray,
    onset_envelopes: dict[str, np.ndarray],
    frame_s: float,
    duration_s: float,
) -> dict:
    """Global BPM, drift CV, meter, beats, downbeats, onset density per signal."""
    stats = rhythm_math.rhythm_stats(beats_s)
    density = {
        name: round(rhythm_math.onset_density(rhythm_math.onset_times(env, frame_s), duration_s), 3)
        for name, env in onset_envelopes.items()
    }
    tempo_t, tempo_bpm = rhythm_math.local_tempo(beats_s)
    return {
        "bpm": round(stats["bpm"], 2),
        "local_tempo": {
            "times": np.round(tempo_t, 3).tolist(),
            "bpm": np.round(tempo_bpm, 2).tolist(),
        },
        "drift_cv": round(stats["drift_cv"], 4),
        "meter": rhythm_math.meter_estimate(beats_s, downbeats_s),
        "beats": np.round(beats_s, 3).tolist(),
        "downbeats": np.round(downbeats_s, 3).tolist(),
        "onset_density": density,
    }


def section_rollup(
    sections: list[dict],
    pitch_hz: np.ndarray,
    sa_hz: float | None,
    beats_s: np.ndarray,
    instruments: list[dict],
    hop_s: float = HOP_S,
) -> list[dict]:
    """Per section: local BPM, top-3 swaras (semitones from Sa), entropy, active instruments."""
    beats = np.asarray(beats_s, dtype=float)
    pitch = np.asarray(pitch_hz, dtype=float)
    out = []
    for sec in sections:
        start, end = sec["start"], sec["end"]
        seg_beats = beats[(beats >= start) & (beats < end)]
        frames = pitch[int(start / hop_s) : int(end / hop_s)]
        swaras, entropy = [], 0.0
        if sa_hz:
            pcd = shruti.pcd_12(shruti.voiced_cents(frames, sa_hz))
            swaras = [int(k) for k in np.argsort(-pcd)[:3] if pcd[k] > 0]
            entropy = round(shruti.entropy_bits(pcd), 4)
        active = [
            inst["name"]
            for inst in instruments
            if any(a < end and b > start for a, b in inst["active_intervals"])
        ]
        out.append(
            sec
            | {
                "bpm": round(rhythm_math.rhythm_stats(seg_beats)["bpm"], 2),
                "dominant_swaras": swaras,
                "entropy_bits": entropy,
                "instruments": active,
            }
        )
    return out
