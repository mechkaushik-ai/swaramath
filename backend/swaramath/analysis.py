"""Stage 3: cached arrays to tonal_analysis. Pure maths, no models, milliseconds.

A tonic override calls this again with `tonic_hz`; nothing upstream re-runs.
"""

import numpy as np

from swaramath.core.math import gamaka, markov, melakarta, scoring, shruti, tdms, tonic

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
    if sa is None:
        empty = np.full((shruti.N_FINE_BINS,) * 2, 1.0 / shruti.N_FINE_BINS**2)
        return out | {"bitmask": 0, "active_semitones": [], "scale_candidates": {}}, empty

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
