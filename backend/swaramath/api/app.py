"""FastAPI service: upload, background analysis with SSE progress, report, tonic override,
export, pattern queries. api extra. Binds to localhost via `swaramath serve`; audio never
leaves the machine.
"""

import json
import os
import re
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel

from swaramath import pipeline
from swaramath.report import SongAnalysisReport
from swaramath.storage import exporters
from swaramath.storage.duckdb_store import Store

SONG_ID = re.compile(r"^[0-9a-f]{16}$")
SUFFIX = re.compile(r"^\.[A-Za-z0-9]{1,8}$")
MAX_UPLOAD_BYTES = 1 << 30  # 1 GiB
MAX_JOBS = 200  # finished jobs beyond this are forgotten (oldest first)
# Host header allow-list: blocks DNS-rebinding pages from reaching the local API.
TRUSTED_HOSTS = ["127.0.0.1", "localhost"]


class TonicOverride(BaseModel):
    hz: float | None = None  # None re-estimates


def cors_origins_from_env() -> list[str]:
    """Exact browser origins (e.g. a Lovable app URL) allowed to call this local engine.
    Comma-separated in SWARAMATH_CORS_ORIGINS; empty means same-origin only (ADR 0003)."""
    raw = os.environ.get("SWARAMATH_CORS_ORIGINS", "")
    return [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]


def create_app(
    cache_root: Path = pipeline.DEFAULT_CACHE,
    db_path: Path | None = None,
    cors_origins: list[str] | None = None,
) -> FastAPI:
    cache_root = Path(cache_root)
    cache_root.mkdir(parents=True, exist_ok=True)
    store = Store(db_path or cache_root / "swaramath.duckdb")
    db_lock = threading.Lock()  # one DuckDB connection shared by the worker and requests
    jobs: dict[str, dict] = {}
    worker = ThreadPoolExecutor(max_workers=1)  # models are heavy: one song at a time
    app = FastAPI(title="SwaraMath", version=pipeline.__version__)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=TRUSTED_HOSTS)
    origins = cors_origins_from_env() if cors_origins is None else cors_origins
    if origins:
        # Added last so it is outermost: the hosted UI's browser talks to 127.0.0.1 directly,
        # so audio still never leaves the machine. Private-network header for Chrome.
        app.add_middleware(
            CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST", "DELETE"],
            allow_headers=["Content-Type"], allow_private_network=True,
        )  # fmt: skip

    def report_path(song_id: str) -> Path:
        if not SONG_ID.match(song_id):
            raise HTTPException(404, "unknown song")
        path = cache_root / song_id / "analysis.json"
        if not path.exists():
            raise HTTPException(404, "unknown song")
        return path

    def analyze(job_id: str, upload: Path, separate: bool, backend: str) -> None:
        job = jobs[job_id]
        try:
            job["status"] = "running"
            report = pipeline.run(
                upload, cache_root, separate=separate, backend=backend,
                on_stage=lambda s: job.update(stage=s),
            )  # fmt: skip
            with db_lock:
                store.upsert(report)
            job.update(status="done", stage="done", song_id=report["metadata"]["song_id"])
        except Exception as exc:  # reported to the client, not raised in the worker
            job.update(status="error", error=f"{type(exc).__name__}: {exc}")
        finally:
            upload.unlink(missing_ok=True)

    @app.post("/songs", status_code=202)
    async def upload(
        file: Annotated[UploadFile, File()],
        separate: Annotated[bool, Form()] = True,
        backend: Annotated[str, Form()] = "auto",
    ) -> dict:
        if backend not in ("auto", "audioflux", "librosa"):
            raise HTTPException(422, "backend must be auto, audioflux or librosa")
        suffix = Path(file.filename or "").suffix
        uploads = cache_root / "uploads"
        uploads.mkdir(exist_ok=True)
        job_id = uuid.uuid4().hex
        dest = uploads / (job_id + (suffix if SUFFIX.match(suffix) else ".bin"))
        size = 0
        with open(dest, "wb") as out:
            while chunk := await file.read(1 << 20):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    out.close()
                    dest.unlink(missing_ok=True)
                    raise HTTPException(413, "file larger than 1 GiB")
                out.write(chunk)
        finished = [k for k, j in jobs.items() if j["status"] in ("done", "error")]
        for k in finished[: max(0, len(jobs) - MAX_JOBS)]:
            del jobs[k]
        jobs[job_id] = {"job_id": job_id, "status": "queued", "stage": None}
        worker.submit(analyze, job_id, dest, separate, backend)
        return jobs[job_id]

    @app.get("/jobs/{job_id}")
    def job_status(job_id: str) -> dict:
        if job_id not in jobs:
            raise HTTPException(404, "unknown job")
        return jobs[job_id]

    @app.get("/jobs/{job_id}/events")
    def job_events(job_id: str) -> StreamingResponse:
        if job_id not in jobs:
            raise HTTPException(404, "unknown job")

        def stream():
            last = None
            while True:
                snap = dict(jobs[job_id])
                if snap != last:
                    yield f"data: {json.dumps(snap)}\n\n"
                    last = snap
                if snap["status"] in ("done", "error"):
                    return
                time.sleep(0.1)

        return StreamingResponse(stream(), media_type="text/event-stream")

    @app.get("/songs")
    def list_songs(limit: int = 200) -> list[dict]:
        with db_lock:
            return store.patterns(limit=min(max(limit, 1), 1000))

    @app.get("/songs/{song_id}/pitch")
    def pitch(song_id: str, stem: Literal["vocals", "bass", "other"] = "vocals") -> dict:
        """Contour for the swara graph: Hz per 16 ms frame, 0.0 = unvoiced. vocals is the lead
        (the mix when not separated); bass and other exist only for separated songs."""
        import numpy as np

        report_path(song_id)
        name = "pitch_hz.npy" if stem == "vocals" else f"pitch_{stem}.npy"
        path = cache_root / song_id / name
        if not path.exists():
            raise HTTPException(404, f"no pitch for {stem}")
        hz = np.load(path)
        return {"hop_s": 0.016, "pitch_hz": np.round(hz, 2).tolist()}

    @app.get("/songs/{song_id}/tdms")
    def tdms(song_id: str) -> dict:
        import numpy as np

        report_path(song_id)
        return {"tdms": np.round(np.load(cache_root / song_id / "tdms.npy"), 7).tolist()}

    @app.get("/songs/{song_id}/audio/{name}")
    def audio(song_id: str, name: str) -> FileResponse:
        """mix or a Demucs stem, streamed to the local workbench only."""
        from swaramath.extractors.demucs_sep import STEMS

        report_path(song_id)
        if name not in ("mix", *STEMS):
            raise HTTPException(404, "unknown stem")
        path = cache_root / song_id / ("mix.flac" if name == "mix" else f"stems/{name}.flac")
        if not path.exists():
            raise HTTPException(404, "stem not separated")
        return FileResponse(path, media_type="audio/flac")

    @app.get("/songs/{song_id}")
    def get_report(song_id: str) -> dict:
        report = exporters.public(json.loads(report_path(song_id).read_text()))
        return SongAnalysisReport.model_validate(report).model_dump()

    @app.post("/songs/{song_id}/tonic")
    def override_tonic(song_id: str, body: TonicOverride) -> dict:
        report_path(song_id)
        if body.hz is not None and not 20.0 <= body.hz <= 2000.0:
            raise HTTPException(422, "hz must be between 20 and 2000")
        report = pipeline.rescore(song_id, body.hz, cache_root)
        with db_lock:
            store.upsert(report)
        return SongAnalysisReport.model_validate(exporters.public(report)).model_dump()

    @app.get("/songs/{song_id}/export")
    def export(song_id: str, format: str = "json") -> PlainTextResponse:
        report = json.loads(report_path(song_id).read_text())
        if format == "csv":
            return PlainTextResponse(exporters.to_csv(report), media_type="text/csv")
        if format == "json":
            return PlainTextResponse(exporters.to_json(report), media_type="application/json")
        raise HTTPException(422, "format must be json or csv")

    @app.delete("/songs/{song_id}")
    def delete(song_id: str) -> dict:
        report_path(song_id)
        with db_lock:
            store.delete(song_id)
        return {"removed": pipeline.purge(cache_root, song_id)}

    @app.get("/patterns")
    def patterns(
        min_entropy: float | None = None,
        max_entropy: float | None = None,
        min_bpm: float | None = None,
        max_bpm: float | None = None,
        raga: str | None = None,
        within_mask: int | None = None,
        has_notes: int | None = None,
        instrument: str | None = None,
        limit: int = 100,
    ) -> list[dict]:
        filters = dict(min_entropy=min_entropy, max_entropy=max_entropy, min_bpm=min_bpm,
                       max_bpm=max_bpm, raga=raga, within_mask=within_mask,
                       has_notes=has_notes, instrument=instrument)  # fmt: skip
        with db_lock:
            return store.patterns(limit=min(max(limit, 1), 1000), **filters)

    return app
