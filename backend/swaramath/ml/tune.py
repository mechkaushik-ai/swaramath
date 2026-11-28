"""Blend-weight tuning on a validation split (SPEC.md: tune all four weights on Saraga)."""

import itertools

import numpy as np

SUBSCORES = ("pcd_cosine", "markov_similarity", "tdms_similarity", "ml_probability")


def simplex(step: float = 0.1):
    """All weight vectors (w1..w4) >= 0 summing to 1 on a `step` grid."""
    n = round(1 / step)
    for a, b, c in itertools.product(range(n + 1), repeat=3):
        if a + b + c <= n:
            yield tuple(round(v * step, 10) for v in (a, b, c, n - a - b - c))


def topk(ranked: list[list[dict]], truth: list[str], weights, k: int = 3) -> float:
    """ranked[i] = candidate dicts with the four sub-scores (scoring.rank_ragas, top=None)."""
    hits = []
    for cands, t in zip(ranked, truth, strict=True):
        w = dict(zip(SUBSCORES, weights, strict=True))
        scored = sorted(cands, key=lambda c: -sum(v * c[s] for s, v in w.items()))
        hits.append(t in [c["name"] for c in scored[:k]])
    return float(np.mean(hits)) if hits else 0.0


def best_weights(ranked, truth, step: float = 0.1, k: int = 3) -> tuple[tuple, float]:
    """Grid search; ties go to the weights closest to the SPEC default (0.3, 0.3, 0.4, 0)."""
    default = np.array([0.3, 0.3, 0.4, 0.0])
    scored = [
        (topk(ranked, truth, w, k), -np.abs(np.array(w) - default).sum(), w) for w in simplex(step)
    ]
    acc, _, w = max(scored)
    return w, acc
