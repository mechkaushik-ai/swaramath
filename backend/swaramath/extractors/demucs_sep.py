"""Stage 1: Demucs htdemucs 4-stem separation. Runs at most once per song (cached on disk)."""

from pathlib import Path

STEMS = ("vocals", "drums", "bass", "other")
MODEL = "htdemucs"


def stem_paths(stems_dir: Path) -> dict[str, Path]:
    return {s: stems_dir / f"{s}.flac" for s in STEMS}


def separate(mix_path: Path, stems_dir: Path, device: str | None = None) -> dict[str, Path]:
    """Write stems/{vocals,drums,bass,other}.flac; no-op when all exist."""
    paths = stem_paths(stems_dir)
    if all(p.exists() for p in paths.values()):
        return paths

    import soundfile as sf
    import torch
    from demucs.api import Separator

    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    separator = Separator(model=MODEL, device=device)
    _, stems = separator.separate_audio_file(Path(mix_path))
    stems_dir.mkdir(parents=True, exist_ok=True)
    for name, path in paths.items():
        tmp = path.with_name(f"{name}.tmp.flac")
        sf.write(tmp, stems[name].cpu().numpy().T, separator.samplerate)
        tmp.replace(path)  # atomic: a crash never leaves a half-written stem that looks cached
    return paths


def model_version() -> str:
    try:
        import demucs

        return f"demucs {demucs.__version__} {MODEL}"
    except ImportError:
        return f"demucs (not installed) {MODEL}"
