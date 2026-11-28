"""Stage 2 beats and downbeats: Beat This! (small0, CPU), librosa beat_track as fallback.

Beat tracking never uses audioFlux (CLAUDE.md). Lazy imports: rhythm extra / features extra.
"""

from pathlib import Path

import numpy as np

CHECKPOINT = "small0"


def track(audio_path: Path) -> tuple[np.ndarray, np.ndarray, str]:
    """Return (beats_s, downbeats_s, model). Falls back to librosa if Beat This! is missing."""
    import soundfile as sf

    y, sr = sf.read(str(audio_path), dtype="float32", always_2d=True)
    mono = y.mean(axis=1)
    try:
        from beat_this.inference import Audio2Beats
    except ImportError:
        return _librosa(mono, sr)
    from importlib.metadata import version

    beats, downbeats = Audio2Beats(checkpoint_path=CHECKPOINT, device="cpu", dbn=False)(mono, sr)
    return (
        np.asarray(beats),
        np.asarray(downbeats),
        f"beat-this {version('beat-this')} {CHECKPOINT}",
    )


def _librosa(mono: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray, str]:
    """Beats only: librosa has no downbeat tracker, so downbeats are empty (meter 0)."""
    import librosa

    # Mean over bands: beat_track's default median envelope is all zero for narrow-band clicks.
    env = librosa.onset.onset_strength(y=mono, sr=sr, hop_length=512)
    _, frames = librosa.beat.beat_track(onset_envelope=env, sr=sr, hop_length=512)
    beats = librosa.frames_to_time(frames, sr=sr, hop_length=512)
    return beats, np.zeros(0), f"librosa-beat_track {librosa.__version__}"
