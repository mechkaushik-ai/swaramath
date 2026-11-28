"""Raga classifier from cached features (SPEC.md P1: k-NN on TDMS + PCD). bench extra.

Feature per song: PCD-12 concatenated with a 30x30 pooled TDMS, each L2-normalised, so pitch
distribution and melodic movement weigh equally. Cosine k-NN gives p_ML for the blend's w4.
"""

import unicodedata
import warnings
from pathlib import Path

import numpy as np

POOL = 4  # 120x120 TDMS -> 30x30


def normalise_name(name: str) -> str:
    """'Kalyāṇi' / 'kalyani' / 'Kalyani ' -> 'kalyani' (Dunya names carry diacritics)."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return "".join(ch for ch in s.lower() if ch.isalnum())


def features(pcd_12: np.ndarray, tdms: np.ndarray) -> np.ndarray:
    p = np.asarray(pcd_12, dtype=float)
    t = np.asarray(tdms, dtype=float).reshape(120 // POOL, POOL, 120 // POOL, POOL).sum((1, 3))
    t = t.ravel()
    return np.r_[p / (np.linalg.norm(p) or 1.0), t / (np.linalg.norm(t) or 1.0)]


class RagaKNN:
    def __init__(self, k: int = 5):
        self.k = k

    def fit(self, x: np.ndarray, labels: list[str]) -> "RagaKNN":
        from sklearn.neighbors import KNeighborsClassifier

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.model = KNeighborsClassifier(
                n_neighbors=min(self.k, len(labels)), metric="cosine", weights="distance"
            ).fit(np.asarray(x), labels)
        return self

    def proba(self, x: np.ndarray) -> list[dict[str, float]]:
        p = self.model.predict_proba(np.atleast_2d(x))
        return [dict(zip(self.model.classes_, map(float, row), strict=True)) for row in p]

    def oof_proba(self, x: np.ndarray, labels: list[str], folds: int = 5) -> list[dict[str, float]]:
        """Out-of-fold training-set probabilities, so blend tuning never sees self-matches."""
        from sklearn.model_selection import KFold, cross_val_predict
        from sklearn.neighbors import KNeighborsClassifier

        folds = min(folds, len(labels))
        k = max(1, min(self.k, len(labels) - -(-len(labels) // folds)))  # smallest fold's train
        model = KNeighborsClassifier(n_neighbors=k, metric="cosine", weights="distance")
        cv = KFold(folds, shuffle=True, random_state=0)
        with warnings.catch_warnings():  # few songs per raga: folds miss classes, expected
            warnings.simplefilter("ignore")
            p = cross_val_predict(model, np.asarray(x), labels, cv=cv, method="predict_proba")
        classes = sorted(set(labels))
        return [dict(zip(classes, map(float, row), strict=True)) for row in p]

    def save(self, path: Path) -> None:
        np.savez(
            path, x=self.model._fit_X, y=np.array(self.model.classes_[self.model._y]), k=self.k
        )

    @classmethod
    def load(cls, path: Path) -> "RagaKNN":
        z = np.load(path)
        return cls(int(z["k"])).fit(z["x"], [str(v) for v in z["y"]])


def topk_accuracy(probs: list[dict[str, float]], truth: list[str], k: int) -> float:
    hits = [t in sorted(p, key=p.get, reverse=True)[:k] for p, t in zip(probs, truth, strict=True)]
    return float(np.mean(hits)) if hits else 0.0
