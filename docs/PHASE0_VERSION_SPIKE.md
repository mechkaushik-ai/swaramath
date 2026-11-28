# Phase 0 version spike

Date: 2026-11-28. Versions from PyPI; "works" means installed into a clean Python 3.12 venv with `uv` and exercised by a small script on Linux x86_64, CPU only.

| Library | Design said | Latest found | Python | Result |
|---|---|---|---|---|
| DuckDB | "2.0" (unverified) | 2.0.1 (2026-11-20) | cp311 + cp312 abi3 wheels | Works: bitmask SQL and `DOUBLE[n]` arrays OK |
| Demucs | "4.1.0, adefossez fork" (unverified) | 4.1.0 (2026-07-11), PyPI homepage is github.com/adefossez/demucs | >= 3.10 | Installs and imports. `htdemucs` weights come from dl.fbaipublicfiles.com; blocked in the cloud sandbox, fine on a normal network |
| SwiftF0 | ONNX model | swift-f0 0.3.0 (2026-09-25) | >= 3.8 | Works: 220 Hz sine gives median 220.005 Hz, 16 ms hop. API: `SwiftF0().detect(audio, sample_rate, fmin, fmax)` returns `pitch_hz, confidence, timestamps, loudness_db`. Pure sine confidence is only ~0.54, so the voicing threshold must be tuned on vocal fixtures |
| Beat This! | small0 on CPU | beat-this 1.1.0 (2026-04-14) | any py3 | Installs and imports. `Audio2Beats(checkpoint_path="small0")` downloads from cloud.cp.jku.at; blocked in the cloud sandbox |
| audioFlux | pre-1.0 | 0.1.9 (2024-05-24, no newer release) | any py3 | Works with numpy 2.5: `mfcc`, `chroma_cqt` agree with librosa on the dominant pitch class. Default frame sizes differ from librosa, so the parity test must set hop/window explicitly. 3.12 shows docstring `SyntaxWarning`s |
| librosa | reference + fallback | 1.0.1 (2026-11-12) | **>= 3.12**, numpy >= 2.1 | Works. Forces the Python 3.12 move (ADR 0001) |
| numba | via librosa | 0.68.1 | >= 3.10, numpy < 2.6 | Works |
| torch / torchaudio | for Demucs, Beat This! | 2.15.0 / 2.11.1 | 3.12 | Works (CPU wheels from download.pytorch.org) |
| FastAPI | API | 0.165.0 | >= 3.11 | Not exercised yet (Phase 5) |
| onnxruntime | SwiftF0 | 1.32.0 | >= 3.11 | Works (via SwiftF0) |
| Gradio | Phase 2 demo | 6.32.0 | >= 3.10 | Not exercised yet (Phase 2) |
| laion-clap | instruments | 1.1.7 | >= 3.7 | Not exercised yet (Phase 4) |

## Follow-ups

- Model weights (Demucs, Beat This!, AST, CLAP) download on first use. Docker image should pre-fetch them, or the first run needs network access.
- Re-run this spike before writing lockfile pins for a phase that adds a heavy dependency.

## Phase 2: feature parity tolerances

Measured on the synthetic fixtures at 44.1 kHz, hop 1024, n_fft 4096 (`tests/test_feature_parity.py`):

- Chroma (CQT): audioFlux and librosa frames align. Time-averaged profile cosine >= 0.99, median per-frame cosine >= 0.95.
- MFCC: audioFlux frames are uncentered and use the HTK mel scale, so the librosa backend uses `center=False, htk=True`. Pearson r >= 0.93 on coefficients 0-5; higher coefficients drift to about 0.88, so only 0-5 are compared. Absolute scales differ (natural log vs dB).

## Phase 3: tonic and pitch notes

- Tonic (`core/math/tonic.py`): pitch class from a folded harmonic-sum salience of the median mix spectrum (a drone dominates; melody fades in the median) plus half-weighted vocal pitch histogram. Salience is scaled by stationarity (median/mean spectral energy: about 0.46 with a tanpura, 0.01 for a bare melody), so a mix without a drone barely moves the estimate. Octave = highest one not above the median voiced pitch. On the drone fixtures at Sa 130, 146.83, 220 and 261.63 Hz the error is under 0.1 Hz.
- Without a drone, the tonic comes from the vocal histogram alone. That works when Sa is the most sung note (Bhupali fixture) and fails on the Yaman phrase, where Sa is rare. The top-3 candidates and `swaramath rescore --tonic` cover this.
- SwiftF0 on a mix with a drone drops lead notes that sit on drone partials (confidence < 0.5 on Re, Ga, Pa and Sa in the Yaman fixture). Pitch therefore runs on the Demucs vocal stem; `--no-separate` is a quick mode only.
- pYIN (librosa, 16 kHz, hop 256) is the no-model fallback when the `pitch` extra is absent. It is about 6 s per 9 s clip on CPU.
