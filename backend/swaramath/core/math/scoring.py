"""Raga ranking blend (SPEC.md "Math engine").

S(r) = w1 cos(PCD, PCD_r) + w2 (1 - D(P, P_r)) + w3 sim_TDMS(r) + w4 p_ML(r),
w = (0.3, 0.3, 0.4, 0.0). Candidates must contain every active pitch class of the song
(bitmask subset); if none do, all ragas are scored so the report is never empty.

Reference profiles come from the catalog until Phase 7 learns them from Saraga:
PCD_r weights scale notes 1, samvadi 1.5, vadi 2; P_r is the transition matrix of
arohana + avarohana (scale up and down when the catalog has none); TDMS_r is computed from
that same phrase rendered as a step contour.
"""

import json
from functools import cache
from pathlib import Path

import numpy as np

from swaramath.core.math.markov import markov_distance, transition_matrix
from swaramath.core.math.melakarta import is_subset
from swaramath.core.math.tdms import tdms, tdms_similarity

CATALOG = Path(__file__).parents[1] / "knowledge" / "ragas_catalog.json"
WEIGHTS = (0.3, 0.3, 0.4, 0.0)
REF_HOP_S = 0.016
REF_NOTE_S = 0.5


@cache
def catalog() -> dict:
    return json.loads(CATALOG.read_text())


def _phrase(raga: dict) -> list[int]:
    if raga.get("arohana") and raga.get("avarohana"):
        return list(raga["arohana"]) + list(raga["avarohana"])
    up = list(raga["scale"]) + [12]
    return up + up[::-1]


@cache
def reference(name: str) -> dict[str, np.ndarray]:
    raga = next(r for r in catalog()["ragas"] if r["name"] == name)
    pcd = np.zeros(12)
    pcd[raga["scale"]] = 1.0
    if raga.get("samvadi") is not None:
        pcd[raga["samvadi"] % 12] = 1.5
    if raga.get("vadi") is not None:
        pcd[raga["vadi"] % 12] = 2.0
    phrase = np.array(_phrase(raga))
    frames = int(round(REF_NOTE_S / REF_HOP_S))
    contour = np.repeat(2.0 ** (phrase / 12.0), frames)  # Sa = 1 Hz
    return {
        "pcd": pcd / pcd.sum(),
        "markov": transition_matrix(np.mod(phrase, 12)),
        "tdms": tdms(contour, 1.0, REF_HOP_S),
    }


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return float(a @ b / (na * nb)) if na and nb else 0.0


def rank_ragas(
    pcd: np.ndarray,
    markov: np.ndarray,
    surface: np.ndarray,
    song_mask: int,
    weights: tuple[float, float, float, float] = WEIGHTS,
    ml_probs: dict[str, float] | None = None,
    top: int = 5,
) -> list[dict]:
    """Top ragas with the blended score and all four sub-scores, best first."""
    ragas = catalog()["ragas"]
    pool = [r for r in ragas if is_subset(song_mask, r["mask"])] or ragas
    out = []
    for r in pool:
        ref = reference(r["name"])
        sub = {
            "pcd_cosine": _cosine(pcd, ref["pcd"]),
            "markov_similarity": 1.0 - markov_distance(markov, ref["markov"]),
            "tdms_similarity": tdms_similarity(surface, ref["tdms"]),
            "ml_probability": (ml_probs or {}).get(r["name"], 0.0),
        }
        score = sum(w * s for w, s in zip(weights, sub.values(), strict=True))
        out.append(
            {
                "name": r["name"],
                "tradition": r["tradition"],
                "score": round(score, 4),
                **{k: round(v, 4) for k, v in sub.items()},
            }
        )
    return sorted(out, key=lambda x: -x["score"])[:top]
