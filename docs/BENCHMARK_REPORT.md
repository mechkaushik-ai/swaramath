# SwaraMath benchmark report

Phase 7 gate (SPEC.md "Goals"). Two kinds of numbers appear here:

- **Synthetic**: catalog ragas rendered as pitch contours, run in CI-like conditions. Every row was
  measured on 2026-11-28 with `seed=0`.
- **Corpus**: Saraga, GTZAN and IRMAS through mirdata. These rows are **pending**. The build sandbox
  cannot reach Zenodo, so the datasets were not downloaded. Run the commands below on a machine
  that has the data and paste the JSON into the tables.

Reports and benchmark output hold numbers only; no audio leaves the machine.

## How to run

```bash
cd backend
uv sync --extra features --extra bench            # + --extra rhythm / --extra instruments as needed
uv run python scripts/benchmark_mir.py synthetic

# corpora: download once with mirdata, e.g.
#   uv run python -c "import mirdata; mirdata.initialize('saraga_carnatic', data_home='$HOME/mir_datasets').download()"
uv run python scripts/benchmark_mir.py saraga --tradition carnatic   --data-home ~/mir_datasets
uv run python scripts/benchmark_mir.py saraga --tradition hindustani --data-home ~/mir_datasets
uv run python scripts/benchmark_mir.py gtzan  --data-home ~/mir_datasets   # needs --extra rhythm
uv run python scripts/benchmark_mir.py irmas  --data-home ~/mir_datasets   # needs --extra instruments
```

## Method

| Task | Data | What is measured |
|---|---|---|
| Tonic | Saraga `ctonic` | Our estimator on the dataset's vocal pitch plus mix salience (first 120 s). Octave-folded error; hit if ≤ 50 cents. |
| Melody | Saraga Carnatic `audio-vocal` vs `pitch-vocal` | SwiftF0 on the isolated vocal track, mir_eval RPA / RCA. Hindustani has no isolated vocal, so it has no melody row. |
| Raga | Saraga, 20 most common ragas | Features at the annotated tonic. 50/50 split. Three scorers: the rule blend at the SPEC weights, k-NN alone, and the blend with tuned weights. |
| Raga ML | same split | k-NN (k=5, cosine, distance-weighted) on PCD-12 + 30×30 pooled TDMS (`swaramath/ml/raga_knn.py`). It supplies `ml_probability` for w4. |
| Blend tuning | train half only | Grid over the weight simplex (step 0.1), maximising top-3 accuracy. The k-NN term uses out-of-fold probabilities, so the test half is never seen. Ties go to the SPEC default (`swaramath/ml/tune.py`). |
| Beat | GTZAN beat annotations | Beat This! (librosa fallback), mir_eval F-measure with a 70 ms window. |
| Instruments | IRMAS, mapped classes | AST+CLAP clip score = max over windows; mAP over flute, guitar, piano, violin, singing voice, keyboard. Cello, clarinet, sax and trumpet have no SwaraMath label and are skipped. |
| Speed | demo cache | Wall time of `rescore` (Stage 3 only). |

## Results

### Synthetic (216 contours, 54 catalog ragas × 4, random Sa between 120 and 300 Hz, no drone)

| Metric | Value | SPEC target |
|---|---|---|
| Tonic within 50 c | 64.8% | ≥ 85% (on Saraga) |
| Tonic median error | 0.4 c | |
| Raga top-1, rule blend (0.3, 0.3, 0.4, 0) | 75.9% | |
| Raga top-3, rule blend | 98.1% | ≥ 70% (on Saraga) |
| Raga top-1 / top-3, k-NN alone | 38.9% / 70.4% | |
| Tuned weights | (0.4, 0.2, 0.4, 0.0) | |
| Raga top-1 / top-3, tuned blend | 77.8% / 99.1% | |

How to read these numbers:

- **Tonic errors are almost all fourth/fifth confusions.** Of the misses, 49 of 76 sit at 400 to
  550 cents. That is the "tonic locks onto Pa or Ma" failure SPEC.md names. The right Sa is
  among the three candidates for 77.8% of songs, so the workbench override fixes it in one click.
  These contours have **no drone**. Real Saraga recordings have a tanpura, and that is what the
  mix-salience term is for: on the drone demos, Sa comes out at 261.9 Hz against a true 261.63 Hz.
- **The raga scores are optimistic.** The catalog ragas were rendered from the same scales and
  vadis that the rule references use. They show the scoring is wired correctly; they do not
  predict accuracy on real recordings.
- **k-NN is weak here by design.** It has only two training examples per raga. On Saraga it gets
  about 10 or more per raga for the top 20.

### Corpus (pending: needs datasets)

| Metric | Saraga Carnatic | Saraga Hindustani | SPEC target |
|---|---|---|---|
| Tonic within 50 c | pending | pending | ≥ 85% |
| Melody RPA / RCA | pending | n/a | baseline |
| Raga top-1 / top-3 (rules) | pending | pending | top-3 ≥ 70% |
| Raga top-1 / top-3 (k-NN) | pending | pending | |
| Raga top-1 / top-3 (tuned) | pending | pending | |
| Tuned weights | pending | pending | |

| Metric | Value | SPEC target |
|---|---|---|
| Beat F-measure (GTZAN) | pending | baseline |
| Instrument mAP (IRMAS, mapped) | pending | baseline |
| First run, 5-minute song, laptop CPU | pending (Demucs + models need weights) | < 10 min |
| Re-score (Stage 3) | 14 ms on 10 s demo songs | seconds |

## Next steps after the corpus run

1. If the tuned Saraga weights beat the default on the test half by more than noise, change
   `WEIGHTS` in `core/math/scoring.py` through an ADR. SPEC fixes the default.
2. Save the Saraga k-NN with `RagaKNN.save` and let `rank_ragas` take its probabilities. That
   only matters once tuning gives w4 > 0.
3. If tonic is below 85%, look at the Pa/Ma share first. The candidate list already holds the fix.
