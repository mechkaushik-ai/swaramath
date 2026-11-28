# ADR 0002: Foote novelty for sections, NumPy archives for Stage 2 outputs

Date: 2026-11-28 · Status: accepted

## Context

SPEC.md names all-in-one-infer (pop/film) and MSAF (classical) for structure, and `instruments.parquet` / `beats.npy` / `downbeats.npy` as Stage 2 outputs.

- all-in-one-infer needs NATTEN and ships CC BY-NC-SA weights. That is a heavy, non-commercial dependency for a P1 feature (SPEC.md lists song structure under "P1: fast follow").
- MSAF's default boundary method is Foote's checkerboard novelty. The package itself pins old librosa and scipy releases that conflict with ADR 0001.
- Parquet needs pyarrow (about 100 MB) only to store one small matrix per song.

## Decision

- Sections come from Foote checkerboard novelty on mix chroma + MFCC 1-12, pooled to 0.5 s, implemented in `core/math/structure.py` with NumPy/SciPy only. Segments are labelled A, B, C by cosine similarity of their mean features. The report's provenance records `foote-novelty (ADR 0002)`.
- Instrument window probabilities are stored in `instruments.npz` (starts, probs, labels, window_s, model). Beats and downbeats share `rhythm.npz` with the model name, so a cache hit still reports provenance.

- Beat This! runs on the mix only, not mix + drums: it was trained on full mixes, and a second drums pass would double the slowest CPU step for little gain. Instruments run on drums + bass + other (SPEC: other + drums), because bass carries the tanpura and harmonium low end.
- Raga candidates are filtered by bitmask subset as SPEC says. When no catalog raga contains every active note (noise or modulation), all ragas are scored instead, so the report never has an empty ranking.

## Consequences

- Structure is MIT, fast and testable on synthetic fixtures, but cruder than all-in-one on pop songs: there are no verse/chorus names, only repeated-letter labels.
- all-in-one-infer can be added later as an optional extractor writing the same `sections.json` shape. The Phase 7 benchmark decides whether that is worth it.
- Phase 5 (DuckDB) reads `.npz` directly. No pyarrow is needed.
