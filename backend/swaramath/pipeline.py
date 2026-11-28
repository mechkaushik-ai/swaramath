"""Stage orchestration and the per-song cache (SPEC.md "Data flow and contracts").

data/cache/<song_id>/
    mix.flac            Stage 0: ffmpeg decode to 44.1 kHz stereo
    stems/*.flac        Stage 1: Demucs (skipped on cache hit)
    features.npz        Stage 2: chroma, mfcc, onset_env per signal (mix + stems)
    pitch_hz.npy        Stage 2: SwiftF0 on the vocal stem (mix without separation), 0.0 = unvoiced
    confidence.npy      Stage 2: SwiftF0 voicing confidence
    salience.npy        Stage 2: folded multi-pitch salience of the mix (tonic evidence)
    tdms.npy            Stage 3: 120x120 TDMS for the current tonic
    analysis.json       the report; `rescore` rewrites only its tonal part

song_id = first 16 hex chars of the file's SHA-256. Nothing here sends audio off the machine.
"""

import hashlib
import json
import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from swaramath import __version__
from swaramath.extractors import demucs_sep, pyin_pitch, swiftf0_pitch

SR = 44100
DEFAULT_CACHE = Path(os.environ.get("SWARAMATH_CACHE", "data/cache"))
DURATION_TOLERANCE_S = 0.05


def song_id(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def ingest(path: Path, cache_root: Path = DEFAULT_CACHE) -> Path:
    """Decode to cache_root/<song_id>/mix.flac once; return the song's cache directory."""
    song_dir = cache_root / song_id(path)
    mix = song_dir / "mix.flac"
    if mix.exists():
        return song_dir
    song_dir.mkdir(parents=True, exist_ok=True)
    tmp = song_dir / "mix.tmp.flac"
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(path)]
    cmd += ["-ar", str(SR), "-ac", "2", "-c:a", "flac", str(tmp)]
    subprocess.run(cmd, check=True)
    tmp.replace(mix)
    return song_dir


def duration_s(path: Path) -> float:
    import soundfile as sf

    info = sf.info(str(path))
    return info.frames / info.samplerate


def check_stems(mix: Path, stems: dict[str, Path]) -> None:
    want = duration_s(mix)
    for name, p in stems.items():
        got = duration_s(p)
        if abs(got - want) > DURATION_TOLERANCE_S:
            raise ValueError(f"stem {name} is {got:.3f} s, mix is {want:.3f} s")


def extract_features(song_dir: Path, signals: dict[str, Path], backend_name: str = "auto") -> str:
    """Write features.npz with <signal>_<feature> arrays; return the backend used."""
    import numpy as np
    import soundfile as sf

    from swaramath import features

    backend = features.get_backend(backend_name)
    arrays = {}
    for name, p in signals.items():
        y, sr = sf.read(str(p), dtype="float32", always_2d=True)
        for key, value in features.extract(y.T, sr, backend).items():
            arrays[f"{name}_{key}"] = value
    np.savez_compressed(song_dir / "features.npz", **arrays)
    return f"{backend.name} {backend.version}"


def run(
    path: Path,
    cache_root: Path = DEFAULT_CACHE,
    separate: bool = True,
    backend: str = "auto",
    separator: Callable[[Path, Path], dict[str, Path]] = demucs_sep.separate,
    pitch_tracker: Callable[[Path], tuple] | None = None,
) -> dict:
    """Stages 0-3. Models run only when their cached arrays are missing."""
    song_dir = ingest(Path(path), cache_root)
    mix = song_dir / "mix.flac"
    signals = {"mix": mix}
    if separate:
        stems = separator(mix, song_dir / "stems")
        check_stems(mix, stems)
        signals |= stems
    feature_backend = extract_features(song_dir, signals, backend)
    pitch_tracker = pitch_tracker or default_tracker()
    extract_pitch(song_dir, signals.get("vocals", mix), pitch_tracker)
    report = {
        "schema_version": "0.3.0-partial",
        "metadata": {
            "song_id": song_dir.name,
            "title": Path(path).stem,
            "duration_s": round(duration_s(mix), 3),
            "sample_rate": SR,
            "stems_dir": str(song_dir / "stems") if separate else None,
        },
        "provenance": {
            "swaramath": __version__,
            "feature_backend": feature_backend,
            "separation": demucs_sep.model_version() if separate else None,
            "pitch": _pitch_version(pitch_tracker),
        },
        "artifacts": {
            name: str(song_dir / f)
            for name, f in [
                ("features", "features.npz"),
                ("pitch_hz", "pitch_hz.npy"),
                ("confidence", "confidence.npy"),
                ("tdms", "tdms.npy"),
            ]
        },
    }
    return _stage3(song_dir, report)


def default_tracker() -> Callable[[Path], tuple]:
    """SwiftF0 when the pitch extra is installed, else the pYIN no-model fallback."""
    from importlib.util import find_spec

    return swiftf0_pitch.track if find_spec("swift_f0") else pyin_pitch.track


def _pitch_version(tracker: Callable) -> str:
    for module in (swiftf0_pitch, pyin_pitch):
        if tracker is module.track:
            return module.model_version()
    return getattr(tracker, "__name__", "custom")


def extract_pitch(song_dir: Path, lead: Path, tracker: Callable[[Path], tuple]) -> None:
    """Write pitch_hz.npy, confidence.npy and salience.npy unless already cached."""
    import numpy as np
    import soundfile as sf

    from swaramath.core.math import tonic

    if not (song_dir / "pitch_hz.npy").exists():
        pitch, conf = tracker(lead)
        np.save(song_dir / "confidence.npy", np.asarray(conf, dtype=np.float32))
        np.save(song_dir / "pitch_hz.npy", np.nan_to_num(np.asarray(pitch, dtype=float)))
    if not (song_dir / "salience.npy").exists():
        y, sr = sf.read(str(song_dir / "mix.flac"), dtype="float32", always_2d=True)
        np.save(song_dir / "salience.npy", tonic.salience_folded(y.T, sr))


def _stage3(song_dir: Path, report: dict, tonic_hz: float | None = None) -> dict:
    import numpy as np

    from swaramath.analysis import tonal_analysis

    pitch = np.load(song_dir / "pitch_hz.npy")
    salience = np.load(song_dir / "salience.npy")
    report["tonal_analysis"], surface = tonal_analysis(pitch, salience, tonic_hz)
    np.save(song_dir / "tdms.npy", surface)
    (song_dir / "analysis.json").write_text(json.dumps(report, indent=2))
    return report


def rescore(song: str, tonic_hz: float | None = None, cache_root: Path = DEFAULT_CACHE) -> dict:
    """Re-run Stage 3 from cached arrays (tonic override). No model, no audio decode."""
    song_dir = cache_root / song
    if (
        song_dir.resolve().parent != cache_root.resolve()
        or not (song_dir / "analysis.json").exists()
    ):
        raise FileNotFoundError(f"no cached analysis for {song!r}")
    report = json.loads((song_dir / "analysis.json").read_text())
    return _stage3(song_dir, report, tonic_hz)


def purge(cache_root: Path = DEFAULT_CACHE, song: str | None = None) -> list[str]:
    """Delete one song's cache (audio, stems, arrays) or all of them. Returns ids removed."""
    if not cache_root.exists():
        return []
    targets = [cache_root / song] if song else [d for d in cache_root.iterdir() if d.is_dir()]
    removed = []
    for d in targets:
        # Only direct children of the cache root; a crafted id like "../x" is ignored.
        if d.is_dir() and d.resolve().parent == cache_root.resolve():
            shutil.rmtree(d)
            removed.append(d.name)
    return removed
