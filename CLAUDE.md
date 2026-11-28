# SwaraMath: agent guide

`SPEC.md` is the contract. Deviations need an ADR in `docs/adr/`. Build one roadmap phase per session; each phase ends with its gate green and one PR.

## Layout

- `backend/swaramath/`: Python 3.12 package (uv). `core/math/` is pure NumPy/SciPy and imports nothing heavier.
- `backend/tests/`: pytest. `@pytest.mark.slow` for real audio or model inference.
- `frontend/`: React + Vite + TypeScript (pnpm).
- `docker/`: backend image (3.12 + ffmpeg + libatomic1) and compose.
- `docs/`: ADRs, spike notes, benchmark report.

## Verify (run before claiming done)

```bash
cd backend && uv sync --extra features --extra api && uv run pytest -m "not slow" -q && uv run ruff check . && uv run ruff format --check .
cd frontend && pnpm install --frozen-lockfile && pnpm exec tsc --noEmit && pnpm build
docker build -f docker/Dockerfile.backend .
```

## Hard constraints

- Python 3.12, `numpy>=2.1,<2.6` (ADR 0001). Intel macOS unsupported outside Docker.
- Demucs only from PyPI `demucs>=4.1,<4.2` (adefossez fork). Never the archived facebookresearch repo, never PyPI `madmom`.
- Heavy libraries (torch, demucs, beat-this, audioflux, librosa, swift-f0, duckdb) are optional extras; import them lazily inside extractors, never at package import.
- Features go through the `FeatureBackend` interface: audioFlux default, librosa fallback. Beat tracking never uses audioFlux.
- AGPL code (Essentia, compIAM) only under `extractors/iam_agpl/`, gated by `ENABLE_IAM_AGPL=true`.
- DSP invariants: see `.claude/rules/dsp-invariants.md`.
- Golden fixtures in `backend/tests/fixtures/` are write-protected: change the generator, not the expected values, and only with a spec reference.
- User audio never leaves the machine; reports hold numbers only.
