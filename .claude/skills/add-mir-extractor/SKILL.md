---
name: add-mir-extractor
description: Add a new model-backed extractor (pitch, rhythm, instruments, structure) to SwaraMath's Stage 2 following the cache and testing conventions.
---
# Add an MIR extractor

1. Put it in `backend/swaramath/extractors/<name>.py` (AGPL code goes in `extractors/iam_agpl/` behind `ENABLE_IAM_AGPL`).
2. Add the library as an optional extra in `backend/pyproject.toml` with a version range checked against PyPI; note it in `docs/PHASE0_VERSION_SPIKE.md` or a new spike note.
3. Import the heavy library inside the function, not at module top.
4. Input: a cached stem path. Output: arrays written under `data/cache/<song_id>/` (`.npy`, `.npz` or `.parquet`). Skip work when the output already exists.
5. Record model name and version for the report's `provenance` block.
6. Tests: a fast test with the model call mocked, plus a `@pytest.mark.slow` test on a synthetic fixture.
7. Run the verify commands in `CLAUDE.md`.
