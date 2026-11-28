"""Benchmark harness (SPEC.md Phase 7). Synthetic mode runs anywhere; corpus modes need mirdata
datasets downloaded to --data-home (Saraga, GTZAN). Reports hold numbers only."""

import numpy as np

from swaramath.analysis import tonal_analysis
from swaramath.core.math import scoring
from swaramath.ml.raga_knn import RagaKNN, features, normalise_name, topk_accuracy
from swaramath.ml.tune import best_weights, topk

HOP_S = 0.016
TONIC_TOL_CENTS = 50.0


def cents_error(est_hz: float | None, ref_hz: float) -> float:
    """Pitch-class error in cents (octave-folded, so 130.8 vs 261.6 Hz is 0)."""
    if not est_hz:
        return 600.0
    d = (1200 * np.log2(est_hz / ref_hz)) % 1200
    return float(min(d, 1200 - d))


def synthetic_song(raga: dict, sa_hz: float, rng: np.random.Generator, n_notes: int = 80):
    """Random walk over the raga's phrase degrees with vadi emphasis, vibrato and rests."""
    phrase = scoring._phrase(raga)
    notes = sorted(set(phrase))
    vadi = raga.get("vadi")
    out = []
    i = rng.integers(len(notes))
    for _ in range(n_notes):
        i = int(np.clip(i + rng.choice([-1, 0, 1, 1, -1, 2, -2]), 0, len(notes) - 1))
        deg = notes[i]
        if vadi is not None and rng.random() < 0.15:
            deg = vadi
        n = int(rng.integers(15, 45))
        t = np.arange(n) * HOP_S
        cents = 100 * deg + 15 * np.sin(2 * np.pi * 5.5 * t) * (rng.random() < 0.3)
        out.append(sa_hz * 2.0 ** (cents / 1200))
        if rng.random() < 0.1:
            out.append(np.zeros(int(rng.integers(5, 20))))
    return np.concatenate(out)


def synthetic(n_per_raga: int = 4, seed: int = 0) -> dict:
    """Tonic, raga (rule blend, k-NN, tuned blend) on rendered catalog ragas, 50/50 split."""
    rng = np.random.default_rng(seed)
    rows = []
    for raga in scoring.catalog()["ragas"]:
        for _ in range(n_per_raga):
            sa = float(rng.uniform(120, 300))
            pitch = synthetic_song(raga, sa, rng)
            tonal, _ = tonal_analysis(pitch, hop_s=HOP_S)
            truth_tonal, surface = tonal_analysis(pitch, tonic_hz=sa, hop_s=HOP_S)
            rows.append(
                {
                    "name": raga["name"],
                    "tonic_err": cents_error(tonal["tonic"]["hz"], sa),
                    "x": features(truth_tonal["pcd_12"], surface),
                    "args": (
                        np.array(truth_tonal["pcd_12"]),
                        np.array(truth_tonal["markov_12x12"]),
                        surface,
                        truth_tonal["bitmask"],
                    ),
                }
            )
    return evaluate(rows, rng)


def evaluate(rows: list[dict], rng: np.random.Generator) -> dict:
    """rows: name, tonic_err, x (k-NN features), args (pcd, markov, surface, mask)."""
    idx = rng.permutation(len(rows))
    train, test = [rows[i] for i in idx[::2]], [rows[i] for i in idx[1::2]]
    truth = [r["name"] for r in test]
    knn = RagaKNN().fit(np.stack([r["x"] for r in train]), [r["name"] for r in train])
    probs = knn.proba(np.stack([r["x"] for r in test]))

    def ranked(rs, ps=None):
        return [
            scoring.rank_ragas(*r["args"], ml_probs=p, top=None)
            for r, p in zip(rs, ps or [None] * len(rs), strict=True)
        ]

    # tune on train with out-of-fold k-NN probs; test stays unseen
    train_probs = knn.oof_proba(np.stack([r["x"] for r in train]), [r["name"] for r in train])
    w, _ = best_weights(ranked(train, train_probs), [r["name"] for r in train])
    test_ranked = ranked(test, probs)
    errs = np.array([r["tonic_err"] for r in rows])
    return {
        "n_songs": len(rows),
        "tonic_within_50c": round(float(np.mean(errs <= TONIC_TOL_CENTS)), 4),
        "tonic_median_err_cents": round(float(np.median(errs)), 2),
        "raga_top1_rules": round(topk(test_ranked, truth, scoring.WEIGHTS, 1), 4),
        "raga_top3_rules": round(topk(test_ranked, truth, scoring.WEIGHTS, 3), 4),
        "raga_top1_knn": round(topk_accuracy(probs, truth, 1), 4),
        "raga_top3_knn": round(topk_accuracy(probs, truth, 3), 4),
        "tuned_weights": list(w),
        "raga_top1_tuned": round(topk(test_ranked, truth, w, 1), 4),
        "raga_top3_tuned": round(topk(test_ranked, truth, w, 3), 4),
    }


def saraga(tradition: str, data_home: str, seed: int = 0, top_ragas: int = 20) -> dict:
    """Saraga via mirdata. Tonic: our estimator on the dataset's vocal pitch + mix salience.
    Raga: features at the annotated tonic, restricted to the `top_ragas` most common (SPEC goal).
    Melody: SwiftF0 on the isolated vocal track (Carnatic multitrack) vs the pitch annotation."""
    import librosa
    import mirdata

    from swaramath.core.math import tonic as tonic_math

    ds = mirdata.initialize(f"saraga_{tradition}", data_home=data_home)
    names = {normalise_name(r["name"]): r["name"] for r in scoring.catalog()["ragas"]}
    rows, melody = [], []
    for track in ds.load_tracks().values():
        md = track.metadata or {}
        ragas = md.get("raaga") or md.get("raags") or []
        pitch = getattr(track, "pitch_vocal", None) or track.pitch
        ref_sa = track.tonic
        if not ragas or not ref_sa or pitch is None:
            continue
        f0 = np.where(np.asarray(pitch.voicing) > 0, pitch.frequencies, 0.0)
        hop = float(np.median(np.diff(pitch.times)))
        sal = None
        if track.audio_path:
            y, sr = librosa.load(track.audio_path, sr=22050, mono=True, duration=120)
            sal = tonic_math.salience_folded(y, sr)
        est, _ = tonal_analysis(f0, sal, hop_s=hop)
        ann, surface = tonal_analysis(f0, tonic_hz=ref_sa, hop_s=hop)
        raw = ragas[0].get("common_name") or ragas[0].get("name", "")
        rows.append(
            {
                "name": names.get(normalise_name(raw), normalise_name(raw)),
                "tonic_err": cents_error(est["tonic"]["hz"], ref_sa),
                "x": features(ann["pcd_12"], surface),
                "args": (
                    np.array(ann["pcd_12"]),
                    np.array(ann["markov_12x12"]),
                    surface,
                    ann["bitmask"],
                ),
            }
        )
        vocal = getattr(track, "audio_vocal_path", None)
        if vocal:
            melody.append(_melody_scores(vocal, pitch))
    if not rows:
        return {"n_songs": 0}
    counts = {}
    for r in rows:
        counts[r["name"]] = counts.get(r["name"], 0) + 1
    keep = set(sorted(counts, key=counts.get, reverse=True)[:top_ragas])
    raga_rows = [r for r in rows if r["name"] in keep]
    out = evaluate(raga_rows, np.random.default_rng(seed))
    errs = np.array([r["tonic_err"] for r in rows])  # tonic over every song, not just top ragas
    out |= {
        "n_songs": len(rows),
        "n_raga_songs": len(raga_rows),
        "n_ragas": len(keep),
        "tonic_within_50c": round(float(np.mean(errs <= TONIC_TOL_CENTS)), 4),
        "tonic_median_err_cents": round(float(np.median(errs)), 2),
    }
    if melody:
        out |= {k: round(float(np.mean([m[k] for m in melody])), 4) for k in melody[0]}
    return out


def _melody_scores(vocal_path: str, ref) -> dict:
    from pathlib import Path

    import mir_eval

    from swaramath.extractors import swiftf0_pitch

    est_hz, _ = swiftf0_pitch.track(Path(vocal_path))
    est_t = np.arange(len(est_hz)) * HOP_S
    ref_hz = np.where(np.asarray(ref.voicing) > 0, ref.frequencies, 0.0)
    s = mir_eval.melody.evaluate(np.asarray(ref.times), ref_hz, est_t, est_hz)
    return {"melody_rpa": s["Raw Pitch Accuracy"], "melody_rca": s["Raw Chroma Accuracy"]}


IRMAS_TO_LABEL = {  # IRMAS codes we have a label for; others (cel, cla, sax, tru) are skipped
    "flu": "flute", "gac": "guitar", "gel": "guitar", "pia": "piano",
    "vio": "violin", "voi": "singing voice", "org": "keyboard",
}  # fmt: skip


def irmas_instruments(data_home: str, limit: int | None = None) -> dict:
    """mAP of AST+CLAP on IRMAS mapped classes; clip score = max over windows."""
    from pathlib import Path

    import mirdata
    from sklearn.metrics import average_precision_score

    from swaramath.extractors import instruments_ast_clap as inst

    ds = mirdata.initialize("irmas", data_home=data_home)
    classes = sorted(set(IRMAS_TO_LABEL.values()))
    y_true, y_score, model = [], [], ""
    for track in list(ds.load_tracks().values())[:limit]:
        labels = {IRMAS_TO_LABEL[c] for c in (track.instrument or []) if c in IRMAS_TO_LABEL}
        if not labels:
            continue
        _, probs, names, model = inst.classify(Path(track.audio_path))
        clip = dict(zip(names, probs.max(axis=0), strict=True))
        y_true.append([c in labels for c in classes])
        y_score.append([clip[c] for c in classes])
    if not y_true:
        return {"n_tracks": 0}
    t, sc = np.array(y_true), np.array(y_score)
    ap = {c: float(average_precision_score(t[:, j], sc[:, j])) for j, c in enumerate(classes)}
    return {
        "n_tracks": len(t),
        "model": model,
        "mAP": round(float(np.mean(list(ap.values()))), 4),
        "ap": {c: round(v, 4) for c, v in ap.items()},
    }


def gtzan_beats(data_home: str, limit: int | None = None) -> dict:
    """Beat F-measure (mir_eval, 70 ms window) of our beat tracker on GTZAN annotations."""
    from pathlib import Path

    import mir_eval
    import mirdata

    from swaramath.extractors import beat_this_rhythm

    ds = mirdata.initialize("gtzan_genre", data_home=data_home)
    scores, model = [], ""
    for track in list(ds.load_tracks().values())[:limit]:
        if track.beats is None:
            continue
        beats, _, model = beat_this_rhythm.track(Path(track.audio_path))
        ref = mir_eval.beat.trim_beats(np.asarray(track.beats.times))
        scores.append(mir_eval.beat.f_measure(ref, mir_eval.beat.trim_beats(beats)))
    return {"n_tracks": len(scores), "model": model, "beat_f": round(float(np.mean(scores)), 4)}
