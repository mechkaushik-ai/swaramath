"""Stage orchestration and the per-song cache (SPEC.md "Data flow and contracts").

data/cache/<song_id>/
    mix.flac            Stage 0: ffmpeg decode to 44.1 kHz stereo
    stems/*.flac        Stage 1: Demucs (skipped on cache hit)
    features.npz        Stage 2: chroma, mfcc, onset_env per signal (mix + stems)
    pitch_hz.npy        Stage 2: SwiftF0 on the vocal stem (mix without separation), 0.0 = unvoiced
    confidence.npy      Stage 2: SwiftF0 voicing confidence
    salience.npy        Stage 2: folded multi-pitch salience of the mix (tonic evidence)
    rhythm.npz          Stage 2: beats, downbeats (Beat This!, librosa fallback), model name
    instruments.npz     Stage 2: AST + CLAP window probabilities (needs the instruments extra)
    sections.json       Stage 2: novelty-based sections from mix features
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
from swaramath.extractors import beat_this_rhythm, demucs_sep, pyin_pitch, swiftf0_pitch

SR = 44100
DEFAULT_CACHE = Path(os.environ.get("SWARAMATH_CACHE", "data/cache"))
DURATION_TOLERANCE_S = 0.05
SCHEMA_VERSION = "1.0.0"
DRONE_SALIENCE = (
    0.5  # salience peak (stationarity / 0.15, capped at 1) above which a drone is present
)


def config_hash() -> str:
    """Short hash of every tunable that changes a number in the report."""
    from swaramath.core.math import instrument_math, scoring, shruti, structure, tdms, tonic

    cfg = {
        "weights": scoring.WEIGHTS,
        "tdms": [tdms.TAU_S, tdms.ALPHA, tdms.SIGMA_BINS],
        "fine_bins": shruti.N_FINE_BINS,
        "tonic": [
            tonic.VOCAL_WEIGHT,
            tonic.N_HARMONICS,
            tonic.TONIC_FMIN,
            tonic.TONIC_FMAX,
            tonic.DRONE_STATIONARITY,
            tonic.SNAP_CENTS,
            DRONE_SALIENCE,
        ],
        "structure": [
            structure.FRAME_S,
            structure.KERNEL_S,
            structure.MIN_SECTION_S,
            structure.LABEL_COSINE,
        ],
        "instruments": instrument_math.ACTIVE_THRESHOLD,
        "voicing": swiftf0_pitch.VOICING_THRESHOLD,
    }
    return hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()[:12]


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

    out = song_dir / "features.npz"
    meta = song_dir / "features.json"
    key = {"backend": backend_name, "signals": sorted(signals)}
    if out.exists() and meta.exists():
        cached = json.loads(meta.read_text())
        if cached["key"] == key:  # same signals and requested backend
            return cached["used"]
    backend = features.get_backend(backend_name)
    arrays = {}
    for name, p in signals.items():
        y, sr = sf.read(str(p), dtype="float32", always_2d=True)
        for key, value in features.extract(y.T, sr, backend).items():
            arrays[f"{name}_{key}"] = value
    np.savez_compressed(out, **arrays)
    used = f"{backend.name} {backend.version}"
    meta.write_text(json.dumps({"key": key, "used": used}))
    return used


def run(
    path: Path,
    cache_root: Path = DEFAULT_CACHE,
    separate: bool = True,
    backend: str = "auto",
    separator: Callable[[Path, Path], dict[str, Path]] = demucs_sep.separate,
    pitch_tracker: Callable[[Path], tuple] | None = None,
    rhythm_tracker: Callable[[Path], tuple] = beat_this_rhythm.track,
    instrument_classifier: Callable[[Path], tuple] | None = None,
    on_stage: Callable[[str], None] = lambda stage: None,
) -> dict:
    """Stages 0-3. Models run only when their cached arrays are missing.

    on_stage(name) is called as each stage starts (the API streams it as progress).
    """
    on_stage("ingest")
    song_dir = ingest(Path(path), cache_root)
    mix = song_dir / "mix.flac"
    signals = {"mix": mix}
    if separate:
        on_stage("separation")
        stems = separator(mix, song_dir / "stems")
        check_stems(mix, stems)
        signals |= stems
    on_stage("features")
    feature_backend = extract_features(song_dir, signals, backend)
    on_stage("pitch")
    pitch_tracker = pitch_tracker or default_tracker()
    extract_pitch(song_dir, signals.get("vocals", mix), pitch_tracker)
    extract_stem_pitch(song_dir, signals, pitch_tracker)
    on_stage("rhythm")
    extract_rhythm(song_dir, mix, rhythm_tracker)
    on_stage("instruments")
    accomp = accompaniment(song_dir, signals)
    extract_instruments(song_dir, accomp, instrument_classifier or default_classifier())
    extract_sections(song_dir)
    on_stage("analysis")
    report = {
        "schema_version": SCHEMA_VERSION,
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
            "rhythm": _npz_model(song_dir / "rhythm.npz"),
            "instruments": _npz_model(song_dir / "instruments.npz"),
            "structure": "foote-novelty (ADR 0002)",
            "config_hash": config_hash(),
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


DISPLAY_STEMS = ("bass", "other")  # pitched accompaniment stems drawn beside the vocal contour


def extract_stem_pitch(song_dir: Path, signals: dict[str, Path], tracker: Callable) -> None:
    """pitch_{stem}.npy for bass and other, for the workbench graph only (analysis stays on
    the lead). On a polyphonic stem the tracker follows the predominant line."""
    import numpy as np

    for stem in DISPLAY_STEMS:
        out = song_dir / f"pitch_{stem}.npy"
        if stem in signals and not out.exists():
            pitch, _ = tracker(signals[stem])
            np.save(out, np.nan_to_num(np.asarray(pitch, dtype=float)))


def default_classifier() -> Callable[[Path], tuple] | None:
    """AST + CLAP when the instruments extra is installed, else None (instruments skipped)."""
    from importlib.util import find_spec

    from swaramath.extractors import instruments_ast_clap

    return instruments_ast_clap.classify if find_spec("transformers") else None


def _npz_model(path: Path) -> str | None:
    import numpy as np

    return str(np.load(path)["model"]) if path.exists() else None


def extract_rhythm(song_dir: Path, mix: Path, tracker: Callable[[Path], tuple]) -> None:
    import numpy as np

    out = song_dir / "rhythm.npz"
    if not out.exists():
        beats, downbeats, model = tracker(mix)
        np.savez(out, beats=np.asarray(beats, float), downbeats=np.asarray(downbeats, float),
                 model=np.array(model))  # fmt: skip


def accompaniment(song_dir: Path, signals: dict[str, Path]) -> Path:
    """drums + bass + other summed to accomp.flac (the mix when there are no stems)."""
    import soundfile as sf

    parts = [signals[k] for k in ("drums", "bass", "other") if k in signals]
    if not parts:
        return signals["mix"]
    out = song_dir / "accomp.flac"
    if not out.exists():
        y, sr = sf.read(str(parts[0]), dtype="float32", always_2d=True)
        for p in parts[1:]:
            y = y + sf.read(str(p), dtype="float32", always_2d=True)[0]
        sf.write(str(out), y, sr)
    return out


def extract_instruments(song_dir: Path, audio: Path, classifier: Callable | None) -> None:
    import numpy as np

    from swaramath.extractors.instruments_ast_clap import WINDOW_S

    out = song_dir / "instruments.npz"
    if classifier is None or out.exists():
        return
    starts, probs, labels, model = classifier(audio)
    np.savez(out, starts=np.asarray(starts, float), probs=np.asarray(probs, float),
             labels=np.array(labels), window_s=WINDOW_S, model=np.array(model))  # fmt: skip


def extract_sections(song_dir: Path) -> None:
    import numpy as np

    from swaramath import features
    from swaramath.core.math import structure

    out = song_dir / "sections.json"
    if out.exists():
        return
    feats = np.load(song_dir / "features.npz")
    stacked = np.vstack([feats["mix_chroma"], feats["mix_mfcc"][1:13]])
    pooled = structure.pool(stacked, features.HOP / SR)
    secs = structure.sections(pooled, duration_s(song_dir / "mix.flac"))
    out.write_text(json.dumps(secs))


def _stage3(song_dir: Path, report: dict, tonic_hz: float | None = None) -> dict:
    import numpy as np

    from swaramath.analysis import rhythm_analysis, section_rollup, tonal_analysis
    from swaramath.core.math import instrument_math

    pitch = np.load(song_dir / "pitch_hz.npy")
    salience = np.load(song_dir / "salience.npy")
    report["tonal_analysis"], surface = tonal_analysis(pitch, salience, tonic_hz)
    drone = float(salience.max()) >= DRONE_SALIENCE
    report["metadata"]["analysis_profile"] = "classical_modal" if drone else "contemporary"
    np.save(song_dir / "tdms.npy", surface)
    report["tonal_analysis"]["tdms_path"] = str(song_dir / "tdms.npy")
    rhythm = np.load(song_dir / "rhythm.npz")
    feats = np.load(song_dir / "features.npz")
    from swaramath import features

    envelopes = {k[: -len("_onset_env")]: feats[k] for k in feats.files if k.endswith("_onset_env")}
    report["rhythm_analysis"] = rhythm_analysis(
        rhythm["beats"], rhythm["downbeats"], envelopes, features.HOP / SR,
        report["metadata"]["duration_s"],
    )  # fmt: skip
    inst_path = song_dir / "instruments.npz"
    if inst_path.exists():
        z = np.load(inst_path)
        report["instruments"] = instrument_math.summarize(
            z["starts"], z["probs"], [str(x) for x in z["labels"]], float(z["window_s"]),
            str(z["model"]),
        )  # fmt: skip
    else:
        report["instruments"] = []
    secs = json.loads((song_dir / "sections.json").read_text())
    report["sections"] = section_rollup(
        secs, pitch, report["tonal_analysis"]["tonic"]["hz"], rhythm["beats"],
        report["instruments"],
    )  # fmt: skip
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
