# SwaraMath: Combined Solution Design

_Design dated Nov 28, 2026. Authoritative build contract; deviations are recorded in `docs/adr/`._

SwaraMath is one local-first app that turns any song into numbers: tonic, raga ranking, 22-shruti profile, scale bitmask, tempo, sections and instruments. It takes the SwaraMath blueprint as the backbone and folds in the simpler plan's quick MVP, trained raga classifier and privacy rules, plus audioFlux for fast features with librosa as the reference.

## The two ideas and how they merge

Both plans aim at the same product: upload a song, get its raga, notes, tempo and instruments as numbers. They differ in depth, not direction, so the combined design keeps the deeper plan's architecture and takes the simpler plan's fastest wins.

Plan A, "Mathematically Analyzing Music, End-to-End Build Plan": a 12-week path. Librosa features, Demucs stems, a Hugging Face instrument classifier, a CNN/RNN raga classifier trained on Saraga, and a Flask or Streamlit app. Strong on getting something usable early.

Plan B, "SwaraMath": a full engineering blueprint. Separate once, analyze many; SwiftF0 pitch; tonic-anchored math (22 shrutis, 12-bit Melakarta/Thaat masks, Shannon entropy, Markov matrices, TDMS, gamaka kinematics); DuckDB for cross-song patterns; FastAPI + React; a 7-phase Claude Code playbook. Strong on rigour and explainability.

Where the plans disagree, this is the call:

| Topic | Plan A | Plan B | Combined decision |
|---|---|---|---|
| Pitch tracking | librosa pYIN | SwiftF0 (ONNX), RMVPE fallback | SwiftF0 default; pYIN kept only as a no-model fallback |
| Raga detection | Trained CNN/RNN on Saraga | Transparent PCD + Markov + TDMS scoring | Both: transparent scores first, trained model added as a fourth scorer once data is in |
| Beat and tempo | librosa / Madmom | Beat This! | Beat This! primary, librosa beat_track fallback (Madmom dropped: build issues) |
| Core features (CQT, chroma, MFCC) | librosa | librosa | audioFlux for speed, librosa as reference and fallback behind one interface |
| Instruments | Wav2Vec2 HF classifier | AST (AudioSet) + CLAP zero-shot | AST + CLAP, so Indian instruments (tanpura, harmonium, mridangam) are covered |
| Stem separation | Demucs or Open-Unmix | Demucs fork + ONNX export | Demucs htdemucs 4-stem, ONNX path for CPU |
| Essentia | Used directly | Behind an AGPL feature flag | Behind the flag, MIT fallbacks always present |
| First UI | CLI + Streamlit | React + WaveSurfer + Plotly | CLI and a Gradio page in Phase 2 for an early demo; React workbench in Phase 6 |
| Storage | JSON report | JSON + DuckDB | JSON report as the contract, mirrored into DuckDB |
| Hosting | Heroku / Streamlit Cloud | Local-first, Kaggle batch, static demo | Local-first (Docker), Kaggle for batch corpus runs |
| Privacy | Do not store user audio | Hash-keyed cache | Cache is local and opt-out; a purge command deletes audio and stems |

## Architecture

SwaraMath pipeline · 5 stages, separate once, analyze many

Neural models (Stages 1 and 2) run once per file and write cached arrays; changing the tonic or a scoring weight re-runs only Stages 3 and 4, so Demucs and SwiftF0 never run twice for the same song.

## Goals and non-goals

v1 succeeds when a musician can drop in a recording and get a numeric breakdown they trust, with every number traceable to a formula.

### Goals

Analyze a 5-minute song end to end on a laptop CPU in under 10 minutes the first time, and re-score after a tonic change in under 100 ms.

Recover the tonic within ±2 Hz and the correct parent Thaat/Melakarta on synthetic fixtures; reach tonic accuracy ≥ 85% and raga top-3 ≥ 70% on a Saraga test split.

Produce one versioned JSON report per song, mirrored into DuckDB, so patterns can be queried across a library.

Show uncertainty: top-3 tonic candidates, raga scores per method, instrument confidence curves.

Run at $0: local Docker, permissive licences by default.

### Non-goals for v1

Hosted multi-user web service. Free tiers cannot run Demucs; local-first first.

Full music transcription to notation or MIDI export for the lead line. Note events are internal only.

Tala (rhythmic cycle) recognition beyond beat count and cycle length estimate. Research-grade; later phase.

Mobile app. Designed for (audioFlux has mobile builds), not built.

Commercial distribution. Saraga and some weights are non-commercial; the licence flags keep that door open.

## Features

P0 is the smallest app that answers "what raga, what tonic, what tempo, which instruments, and why". P1 makes it pleasant and smarter; P2 is designed for but not built.

### P0: must ship

| Feature | Acceptance criteria |
|---|---|
| Ingest and cache | WAV/MP3/FLAC/OGG decoded by ffmpeg to 44.1 kHz; SHA-256 keyed cache; a second run on the same file skips separation (< 50 ms cache hit) |
| Stem separation | Demucs htdemucs gives vocals, drums, bass, other; stems match input duration; never runs twice per file |
| Lead pitch | SwiftF0 on the vocal stem writes pitch_hz.npy + confidence.npy; unvoiced frames stored as 0.0 Hz and never produce NaN |
| Tonic | Top-3 candidates (primary plus its fourth/fifth rotations); manual override re-runs math only in < 100 ms |
| Scale and raga | 12-bit bitmask, top-3 Melakarta and Thaat, top-5 ragas with per-method scores (PCD, Markov, TDMS) |
| Microtones | 22-shruti weights and per-swara moments (peak, mean, std, skew, kurtosis) |
| Rhythm | Global BPM, beats, downbeats, tempo drift (CV), per-stem onset density; 120 BPM fixture recovers 120 ± 1 |
| Instruments | AST + CLAP per 10 s window (5 s hop) with confidence and active intervals, incl. tanpura, harmonium, tabla, sitar, mridangam |
| Report and store | One SongAnalysisReport JSON (schema 1.0.0), mirrored into DuckDB; JSON/CSV export |
| CLI | swaramath analyze song.mp3 --profile classical -o report.json |
| Privacy | swaramath purge <song_id or --all> deletes audio, stems and arrays; no audio leaves the machine |

### P1: fast follow

Gradio quick page (Phase 2) for upload and report view, then the React workbench: synced stem mixer, pitch contour with shruti gridlines, Markov and TDMS heatmaps, instrument timeline, tonic drone button for checking Sa by ear.

Song structure: all-in-one-infer for pop/film, MSAF for classical; per-section BPM, entropy, swaras, instruments.

Contemporary profile: Basic Pitch on the other stem, sliding-window key tracking, a "modulating / non-classical" flag.

Trained raga classifier (from Plan A) on Saraga features, added as a fourth scorer with its own weight.

Cross-song pattern explorer: parameterized SQL over bitmask, raga, entropy, BPM, instrument.

AGPL plugin (opt-in): Essentia TonicIndianArtMusic, compIAM FTANet-Carnatic and raga models.

### P2: designed for, not built

Browser-only demo (SwiftF0 WASM + CLAP via transformers.js) on static hosting.

Mobile app reusing audioFlux on-device features.

Tala recognition, phrase (pakad) discovery, fine-tuned Indian instrument classifier.

Commercial build: AGPL off, non-commercial weights swapped for MIT/CC BY alternatives.

## Tech stack

Python 3.12 backend, TypeScript frontend, everything free; permissive licences in the default build, AGPL only behind a flag.

| Layer | Primary | Fallback | Licence |
|---|---|---|---|
| Decode and resample | ffmpeg + soundfile | librosa.load | LGPL binary / BSD / ISC |
| Spectral features (CQT, NSGT, wavelet, chroma, MFCC, spectral stats) | audioFlux | librosa | MIT / ISC |
| Stem separation | Demucs htdemucs (adefossez fork) | StemSplit demucs-onnx for CPU | MIT |
| Lead pitch (F0) | SwiftF0 ONNX | RMVPE; librosa pYIN as no-model fallback | MIT / Apache-2.0 / ISC |
| Polyphonic notes | Basic Pitch (ONNX) | librosa CQT peak tracking | Apache-2.0 |
| Tonic | Pure-Python multi-pitch salience + KDE | Essentia TonicIndianArtMusic (AGPL flag) | MIT / AGPL |
| Beat, downbeat, tempo | Beat This! (small0 on CPU) | librosa beat_track | MIT / ISC |
| Structure | all-in-one-infer (pop/film) | MSAF (classical) | MIT code, CC BY-NC-SA weights / MIT |
| Instruments | AST AudioSet ONNX + CLAP zero-shot | PANNs CNN14 | BSD-3 / Apache-2.0 / MIT |
| Raga ML (P1) | scikit-learn k-NN on TDMS + small PyTorch classifier | compIAM raga models (AGPL flag) | BSD / BSD |
| Evaluation and datasets | mir_eval, mirdata |  | MIT |
| API | FastAPI + background worker + SSE |  | MIT |
| Storage | DuckDB (embedded) + .npy cache |  | MIT |
| Frontend | React + Vite + TS, wavesurfer.js, Plotly.js, d3 | Gradio page for early demo | BSD / MIT / ISC / Apache-2.0 |
| Tooling | uv, ruff, pytest, pnpm, Docker Compose, GitHub Actions |  |  |

Why audioFlux and librosa together. audioFlux has a C core, so its transforms (CQT, NSGT, wavelets) and chroma/MFCC run much faster than librosa, and it ships mobile builds. But it is pre-1.0, releases slowly and has no beat or tempo tracking. librosa is the field's reference implementation. So both sit behind one FeatureBackend interface: audioFlux by default, librosa when audioFlux is missing or fails, and a parity test that checks both give the same chroma and MFCC within a set tolerance on fixtures. Beat tracking never depends on audioFlux.

Pins to respect: Python 3.12, numpy>=2.1,<2.6 (librosa 1.x floor, numba 0.68 ceiling), demucs from PyPI 4.1.x only (the adefossez fork; never the archived facebookresearch repo), never PyPI madmom. Changed from 3.11 / numpy<2.3 by `docs/adr/0001-python-3.12.md` after the Phase 0 spike.

## Data flow and contracts

Heavy neural work runs once per file and is cached as arrays; all the maths reads those arrays, so changing the tonic or a scoring weight never re-runs a model.

Ingest (Stage 0). Hash the file (SHA-256, first 16 chars = song_id), decode to 44.1 kHz stereo, write data/cache/<hash>/mix.flac.

Separate (Stage 1). Demucs writes stems/{vocals,drums,bass,other}.flac. Skipped on cache hit.

Extract (Stage 2, parallel per stem).

vocals: SwiftF0 to pitch_hz.npy, confidence.npy (16 ms hop)

mix + drums: Beat This! to beats.npy, downbeats.npy

other + drums: AST + CLAP windows to instruments.parquet

all stems: audioFlux/librosa features to features.npz (CQT chroma, MFCC, onset envelope)

mix or stems: structure model to sections.json

Project (Stage 3, pure maths, milliseconds). Tonic estimate, cents conversion, PCD, 22-shruti weights, swara moments, bitmask, Markov matrix, TDMS, gamaka kinematics, rhythm stats, raga ranking.

Aggregate (Stage 4). Per-section rollups, build SongAnalysisReport, upsert DuckDB rows.

Serve. CLI writes JSON; API returns it; UI renders it. Tonic override calls Stage 3 + 4 only.

### SongAnalysisReport (schema 1.0.0), top-level keys

| Key | Holds |
|---|---|
| metadata | title, duration, sample rate, analysis_profile (classical_modal or contemporary), stems_dir |
| tonal_analysis | tonic Hz + confidence + source, top-3 tonic candidates, bitmask, active semitones, entropy, pcd_12, shruti_22_weights, swara_moments, markov_12x12, TDMS path, gamaka_profile, scale_candidates (Melakarta, Thaat, raga top-5 with per-method scores) |
| rhythm_analysis | global BPM, drift CV, meter estimate, beats, downbeats, onset density per stem |
| instruments | name, source model, mean confidence, coverage, active intervals |
| sections | label, start/end, local BPM, dominant swaras, entropy, active instruments |
| provenance | model names + versions, feature backend used (audioFlux or librosa), config hash |

provenance is new versus Plan B: it records which backend and model versions produced each number, so results stay reproducible when audioFlux or a model is upgraded.

DuckDB tables: songs (one row per song, scalar metrics plus pcd_12 DOUBLE[12], shruti_22 DOUBLE[22]), song_instruments, song_sections, plus raga_catalog (72 Melakartas, 10 Thaats, ~50 ragas with arohana, avarohana, vadi, samvadi). The bitmask subset query (song_mask & parent_mask) = song_mask finds every compatible parent scale.

## Math engine

Everything after Stage 2 is pure NumPy/SciPy in backend/core/math/, fully unit-tested on synthetic WAVs. These are the formulas the code must match (detail and the full 22-shruti table are in Plan B, Section 3).

Tonic-relative cents for each voiced frame f (unvoiced frames, f = 0, are skipped), folded into 120 bins of 10 cents:

$$
c(t) = 1200 \log_2 \frac{f(t)}{f_{Sa}}, \qquad \tilde c(t) = c(t) \bmod 1200, \qquad b(t) = \left\lfloor \tilde c(t) / 10 \right\rfloor
$$

Scale bitmask from the active pitch classes k (Yaman = 2773, Bhupali = 661):

$$
B = \sum_{k \in K} 2^{k}
$$

Shannon tonal entropy over the 12-bin pitch-class distribution p (pentatonic ≤ 2.32 bits, ceiling 3.58):

$$
H = -\sum_{k=0}^{11} p_k \log_2 p_k
$$

Markov distance between two songs' row-normalised 12×12 transition matrices P and Q, using Jensen-Shannon divergence (base 2, so 0 to 1), averaged over rows:

$$
D(P,Q) = \frac{1}{12} \sum_{i} \mathrm{JSD}(P_i \,\|\, Q_i)
$$

TDMS (Gulati et al.): a 120×120 surface counting how often bin a is followed by bin b after lag τ = 0.3 s, power-compressed (α = 0.75), circularly smoothed (σ = 2 bins) and L1-normalised.

Raga ranking blend. Candidates are first filtered by bitmask compatibility with the song, then scored:

S(r) = w_1 \cos(\mathrm{PCD}, \mathrm{PCD}_r) + w_2 \left(1 - D(P, P_r)\right) + w_3\, \mathrm{sim}_{TDMS}(r) + w_4\, p_{ML}(r)

Start with w = (0.3, 0.3, 0.4, 0) using reference profiles from the raga catalog and Saraga. When the Plan A classifier is trained (P1), set w4 > 0 and tune all four weights on a Saraga validation split. Every report stores the four sub-scores, so users see why a raga ranked where it did.

Gamaka kinematics: pitch velocity and curvature from the smoothed unfolded contour, glide fraction (frames above 150 cents/s), vibrato rate and depth from an FFT of the detrended contour in the 2 to 10 Hz band. Rhythm: inter-beat intervals, median BPM, local tempo curve, drift = coefficient of variation.

## Proposed repo structure

One monorepo, swaramath. The rule that keeps it fast to build: core/math imports nothing heavier than NumPy/SciPy, so its tests run in seconds on every change.

```
swaramath/
├── CLAUDE.md                     # short map, verify commands, hard constraints (<200 lines)
├── SPEC.md                       # this design, as the authoritative contract
├── .claude/
│   ├── settings.json             # Stop hook: pytest -m "not slow" + ruff
│   ├── rules/dsp-invariants.md   # 0.0 Hz unvoiced, cents % 1200, TDMS defaults
│   ├── agents/mir-reviewer.md    # read-only spec auditor
│   └── skills/add-mir-extractor/SKILL.md
├── backend/
│   ├── pyproject.toml            # uv, Python 3.12, numpy>=2.1,<2.6
│   ├── swaramath/
│   │   ├── cli.py                # analyze, separate, purge, rescore
│   │   ├── pipeline.py           # stage orchestration + cache
│   │   ├── core/
│   │   │   ├── math/             # shruti, melakarta, markov, tdms, gamaka, rhythm_math, tonic, scoring
│   │   │   └── knowledge/        # ragas_catalog.json + generator + schema
│   │   ├── features/             # FeatureBackend: audioflux_backend.py, librosa_backend.py
│   │   ├── extractors/           # demucs_sep, swiftf0_pitch, beat_this_rhythm, instruments_ast_clap, structure
│   │   │   └── iam_agpl/         # essentia_tonic, compiam_* (ENABLE_IAM_AGPL)
│   │   ├── ml/                   # raga classifier training + inference (P1)
│   │   ├── storage/              # duckdb_store, migrations.sql, exporters
│   │   ├── api/                  # FastAPI routes, jobs, SSE
│   │   └── report.py             # Pydantic SongAnalysisReport
│   ├── scripts/benchmark_mir.py  # mirdata + mir_eval on Saraga etc.
│   └── tests/
│       ├── fixtures/generate_synthetic.py   # Bhupali, Yaman, kampita, 120 BPM click
│       ├── test_math_core.py
│       ├── test_feature_parity.py           # audioFlux vs librosa
│       └── test_pipeline_e2e.py             # @slow
├── frontend/                     # React + Vite + TS, wavesurfer.js, plotly.js
├── demo/gradio_app.py            # early demo (Phase 2), removed once frontend lands
├── notebooks/kaggle_batch.ipynb  # batch corpus runs on free GPUs
├── docker/                       # Dockerfile.backend (3.12 + ffmpeg + libatomic1), compose
├── docs/                         # ADRs, BENCHMARK_REPORT.md
└── .github/workflows/ci.yml      # fast tests + lint + typecheck on every PR
```

## Roadmap

Eight phases, about 12 to 14 weeks part-time (estimate, matching Plan A's 12-week horizon). Each phase ends with an automated gate and becomes one or two pull requests; a usable demo exists from Phase 2.

- Phase 0, bootstrap (week 1). Repo, SPEC.md, CLAUDE.md, uv + Docker (Python 3.12, ffmpeg), CI, Vite skeleton, smoke test. Gate: docker build passes; pytest, ruff, tsc --noEmit green in CI. Also a half-day spike confirming current versions of Demucs fork, SwiftF0, Beat This!, audioFlux, DuckDB.
- Phase 1, math core (weeks 2 to 3). Synthetic fixtures (Bhupali, Yaman phrase, 5.5 Hz kampita, 120 BPM click), all core/math modules, raga catalog. Gate: Yaman mask = 2773, entropy = 2.7778 bits, shruti deltas exact, TDMS sums to 1.0; mir-reviewer pass.
- Phase 2, ingest + stems + features + first demo (weeks 3 to 5). Hash cache, Demucs, FeatureBackend (audioFlux + librosa), CLI analyze, Gradio page showing raw features. Gate: second run hits cache < 50 ms; four stems with matching duration; feature parity test passes.
- Phase 3, pitch, tonic, raga ranking (weeks 5 to 7). SwiftF0, tonic estimator with top-3 candidates, blend scoring, AGPL plugin wrappers behind the flag. Gate: synthetic tonic within ±2 Hz; Yaman in top 3; override re-scores without touching models.
- Phase 4, rhythm, structure, instruments (weeks 7 to 9). Beat This!, all-in-one-infer / MSAF, AST + CLAP, section aggregator. Gate: 120 ± 1 BPM on fixture; Demucs invoked once per file; mir-reviewer pass.
- Phase 5, storage + API (weeks 9 to 10). DuckDB store, exporters, FastAPI jobs + SSE, tonic override endpoint, pattern query endpoint. Gate: upload to report to override round-trip test; override < 100 ms.
- Phase 6, React workbench (weeks 10 to 12). Stem mixer, pitch + shruti view, heatmaps, instrument timeline, pattern explorer, tonic drone. Gate: typecheck + build; Playwright smoke screenshot; mir-reviewer pass.
- Phase 7, real-world validation + raga ML (weeks 12 to 14). benchmark_mir.py on Saraga, IRMAS/OpenMIC subsets via Kaggle; train the Plan A raga classifier on Saraga features; tune blend weights. Gate: docs/BENCHMARK_REPORT.md with tonic, melody, beat and instrument scores against the Goals targets.
Work rules carried over from Plan B: one phase per Claude Code session (/clear between), Stop hook enforces tests and lint, golden fixtures are write-protected.

## Testing and validation

Three test layers: synthetic fixtures prove the formulas, mocked tests keep CI fast, real corpora measure accuracy.

| Layer | What it checks | Target | Runs |
|---|---|---|---|
| Math unit tests | Formulas on generated WAVs: bitmasks, entropy, shruti deltas, TDMS normalisation, NaN-free silence and < 5 s clips | 100% pass, < 5 s total | Every edit (Stop hook) and every PR |
| Feature parity | audioFlux vs librosa chroma and MFCC on fixtures | Agreement within a tolerance set in Phase 2 | Every PR |
| Extractor tests | Wrappers with mocked inference; real-audio versions marked slow | Pass | PR (mocked), nightly (slow) |
| End to end | Upload, report, override, export | Override < 100 ms; cache hit < 50 ms | Nightly |
| Tonic accuracy | Saraga tonic annotations | ≥ 85% within 50 cents | Phase 7 |
| Melody | Saraga pitch, mir_eval RPA / RCA | Baseline recorded, then improved | Phase 7 |
| Raga | Saraga split, top-1 and top-3 | Top-3 ≥ 70% on the 10 to 20 most common ragas | Phase 7 |
| Beat | Saraga / annotated rhythm sets, F-measure | Baseline recorded | Phase 7 |
| Instruments | OpenMIC-2018 and IRMAS subsets, mAP | Baseline recorded | Phase 7 |
| Speed | 5-minute song on laptop CPU | < 10 min first run, seconds on re-score | Phase 7 |
| Musician review (from Plan A) | 3 to 5 musicians try their own recordings | Feedback logged as issues | After Phase 6 |

Targets marked "baseline recorded" have no published number we can promise yet; Phase 7 sets them.

## Risks and mitigations

The biggest risks are musical (wrong tonic, mixed ragas) and ecosystem churn, not code.

| Risk | Effect | Mitigation |
|---|---|---|
| Tonic locks onto Pa or Ma | Every downstream number shifts | Top-3 candidates, drone button to check by ear, instant override |
| Film/pop songs modulate or mix ragas | One global raga label is misleading | Contemporary profile, per-section scales, "modulating" flag |
| Instruments share the "other" stem | AST/CLAP cross-talk, low confidence | Confidence curves with a slider, never a hard count |
| CLAP untested on Indian ensembles | Zero-shot labels unreliable | Mark as zero-shot in UI; P2 linear probe on Saraga multitracks |
| audioFlux pre-1.0, slow releases | API break or missing wheel | Pinned version, FeatureBackend fallback to librosa, parity test |
| Upstream Demucs archived; fork versions unverified | Install breaks | Pin fork commit; ONNX export as alternative; Phase 0 version spike |
| Version claims in Plan B (e.g. DuckDB 2.0, Demucs 4.1.0, essentia wheel pins) not independently checked | Wrong pins | Verify in the Phase 0 spike before writing lockfile |
| Demucs slow on CPU (minutes per song) | Poor first-run experience | Cache, ONNX vocals-only path, progress via SSE, Kaggle for batches |
| Small labelled raga data, many ragas | Trained model overfits | Start with transparent scorers; ML limited to 10 to 20 ragas; report per-method scores |
| Licence contamination (AGPL, NC weights) | Blocks future commercial use | Feature flag, CI check that no AGPL import leaks outside iam_agpl/ |
| Agent drift during the Claude Code build | Wrong libraries, silent NaNs | CLAUDE.md constraints, scoped rules, Stop hook, mir-reviewer subagent |

## Licensing and privacy

The app code is MIT; the default build uses only permissive dependencies, and anything restrictive is opt-in and labelled.

AGPL-3.0 (Essentia, compIAM): only under extractors/iam_agpl/, off unless ENABLE_IAM_AGPL=true. Fine for personal and open-source use.

Non-commercial data and weights: Saraga, IRMAS, MedleyDB (CC BY-NC-SA) and all-in-one-infer weights. Fine for research and a personal tool; a commercial build swaps to MSAF and trains only on CC BY data such as OpenMIC-2018.

User audio: processed on the user's machine only. Stems and arrays cache locally for speed; swaramath purge removes them; a --no-cache flag analyzes and deletes in one go. Reports hold numbers, never audio.

Copyright: the app analyzes audio the user supplies and outputs numeric features; it does not redistribute recordings.

## Open questions

None of these block Phase 0; defaults in brackets are what the build will assume.

- Personal / open-source tool, or a possible commercial product later? [Open source, MIT, AGPL plugin allowed]
- Who is the first user: you, Carnatic or Hindustani musicians, or film/pop listeners? [Classical first, contemporary profile in P1]
- Which 10 to 20 ragas matter most for the first accuracy target? [Most frequent in Saraga]
- Main machine: OS, RAM, GPU? [Laptop CPU, Docker; Apple MPS or CUDA used if present]
- Repo name and visibility on GitHub? [swaramath, private; created 2026-11-28]
- Is the Gradio demo in Phase 2 wanted, or go straight to the React workbench? [Keep it; it is a day of work]
## Sources

Plan A: "Mathematically Analyzing Music – End-to-End Build Plan" (uploaded Word doc).

Plan B: "SwaraMath: End-to-End Technical Build Plan" (uploaded Mathematical_Music_Analysis_App_Plan.docx), incl. its 144 cited works; library versions, benchmarks and free-tier limits are taken from it and are to be re-verified in Phase 0.

audioFlux, reviewed earlier in this project.

Gulati et al., Time-delayed melody surfaces for Rāga recognition (TDMS).

