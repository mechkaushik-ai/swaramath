---
paths: ["backend/swaramath/**", "backend/tests/**"]
---
# DSP invariants (from SPEC.md, Math engine)

- Unvoiced pitch frames are stored as `0.0` Hz, never NaN. Every math function skips `f == 0` frames and must return finite output on silence and on clips shorter than 5 s.
- Tonic-relative cents: `c = 1200 * log2(f / f_sa)`, folded with `c % 1200`, binned into 120 bins of 10 cents.
- Pitch-class bitmask: `B = sum(2**k for k in active)`. Yaman = 2773, Bhupali = 661.
- Entropy is base 2 over the 12-bin PCD. Pentatonic <= 2.32 bits, ceiling log2(12) = 3.58.
- Markov distance: mean over 12 rows of Jensen-Shannon divergence, base 2 (range 0..1), on row-normalised 12x12 matrices.
- TDMS defaults: 120x120 bins, lag tau = 0.3 s, power compression alpha = 0.75, circular Gaussian smoothing sigma = 2 bins, L1-normalised (sums to 1.0).
- Raga blend default weights `w = (0.3, 0.3, 0.4, 0.0)` for (PCD cosine, 1 - Markov distance, TDMS similarity, ML probability). Every report stores all four sub-scores.
- SwiftF0 hop is 16 ms. Analysis sample rate is 44.1 kHz after ingest; resample per model as it requires.
