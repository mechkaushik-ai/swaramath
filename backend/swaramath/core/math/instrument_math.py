"""Instrument window probabilities to per-instrument summaries (SPEC.md "instruments")."""

import numpy as np

ACTIVE_THRESHOLD = 0.3


def summarize(
    starts_s: np.ndarray,
    probs: np.ndarray,
    labels: list[str],
    window_s: float,
    source: str,
    threshold: float = ACTIVE_THRESHOLD,
) -> list[dict]:
    """probs is (n_windows, n_labels). Returns active instruments, most confident first.

    coverage = fraction of windows at or above threshold; active intervals merge overlapping
    active windows. Instruments never active are left out.
    """
    starts = np.asarray(starts_s, dtype=float)
    p = np.asarray(probs, dtype=float).reshape(len(starts), len(labels))
    out = []
    for j, name in enumerate(labels):
        active = p[:, j] >= threshold
        if not active.any():
            continue
        intervals: list[list[float]] = []
        for s in starts[active]:
            if intervals and s <= intervals[-1][1]:
                intervals[-1][1] = s + window_s
            else:
                intervals.append([s, s + window_s])
        out.append(
            {
                "name": name,
                "source": source,
                "mean_confidence": round(float(p[active, j].mean()), 4),
                "coverage": round(float(active.mean()), 4),
                "active_intervals": [[round(a, 2), round(b, 2)] for a, b in intervals],
            }
        )
    return sorted(out, key=lambda x: -x["mean_confidence"] * x["coverage"])
