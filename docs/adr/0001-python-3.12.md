# ADR 0001: Python 3.12 and numpy 2.x instead of Python 3.11 and numpy<2.3

Date: 2026-11-28 · Status: accepted

## Context

The design pinned Python 3.11 and `numpy>=1.23,<2.3`. The Phase 0 version spike (`docs/PHASE0_VERSION_SPIKE.md`) found:

- librosa 1.0.0 (2026-08-11) and 1.0.1 (2026-11-12) require Python >= 3.12 and numpy >= 2.1. The last release that runs on 3.11 is 0.11.0 (2025-03-11).
- numba 0.68.1 supports numpy < 2.6, so the old `<2.3` ceiling is no longer needed.
- Every other library in the stack (audioFlux 0.1.9, SwiftF0 0.3.0, Beat This! 1.1.0, Demucs 4.1.0, DuckDB 2.0.1, torch 2.15, FastAPI, onnxruntime) installs and imports on 3.12 with numpy 2.5.

## Decision

Target Python 3.12 and `numpy>=2.1,<2.6`. librosa is the reference implementation the parity test compares audioFlux against, so it should be the current major version.

## Consequences

- Docker base image is `python:3.12-slim`.
- audioFlux 0.1.9 prints `SyntaxWarning: invalid escape sequence` on 3.12 import (docstrings only). Pytest filters it; it does not affect results.
- If a dependency later needs 3.11, librosa 0.11 is the fallback; the FeatureBackend interface hides the difference.
- Intel macOS is not a supported platform: demucs 4.1.0 pins `numpy<2` and `torch<2.3` there, which conflicts with librosa 1.x. `backend/pyproject.toml` limits uv resolution to Linux, Windows and Apple Silicon macOS. Intel Mac users run the Docker image.
