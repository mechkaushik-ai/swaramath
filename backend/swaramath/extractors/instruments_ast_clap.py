"""Stage 2 instruments: AST (AudioSet) + CLAP zero-shot per 10 s window, 5 s hop.

Both run through Hugging Face transformers (instruments extra), imported lazily. AST scores an
instrument only when AudioSet has a label of that name; CLAP covers every name, so Indian
instruments missing from AudioSet still get a score (each label vs one negative prompt, so
scores are independent). Per window, confidence = max of the two.
"""

from pathlib import Path

import numpy as np

AST_MODEL = "MIT/ast-finetuned-audioset-10-10-0.4593"
CLAP_MODEL = "laion/clap-htsat-unfused"
WINDOW_S, HOP_S = 10.0, 5.0
NEGATIVE_PROMPT = "silence or background noise"
LABELS = [
    "tanpura", "harmonium", "tabla", "sitar", "mridangam", "veena", "violin", "flute",
    "sarangi", "santoor", "shehnai", "ghatam", "guitar", "piano", "drum kit", "bass guitar",
    "keyboard", "singing voice",
]  # fmt: skip


def windows(y: np.ndarray, sr: int) -> tuple[np.ndarray, list[np.ndarray]]:
    """Start times and 10 s chunks every 5 s; a clip shorter than 10 s is one chunk."""
    win, hop = int(WINDOW_S * sr), int(HOP_S * sr)
    starts = list(range(0, max(1, len(y) - win + hop), hop)) or [0]
    return np.array(starts) / sr, [y[s : s + win] for s in starts]


def classify(audio_path: Path) -> tuple[np.ndarray, np.ndarray, list[str], str]:
    """Return (window starts s, probs (n_windows, n_labels), labels, model string)."""
    import librosa
    import soundfile as sf
    import torch
    from transformers import (
        ASTFeatureExtractor,
        ASTForAudioClassification,
        ClapModel,
        ClapProcessor,
    )

    y, sr = sf.read(str(audio_path), dtype="float32", always_2d=True)
    y16 = librosa.resample(y.mean(axis=1), orig_sr=sr, target_sr=16000)
    y48 = librosa.resample(y.mean(axis=1), orig_sr=sr, target_sr=48000)
    starts, chunks16 = windows(y16, 16000)
    _, chunks48 = windows(y48, 48000)

    ast_fe = ASTFeatureExtractor.from_pretrained(AST_MODEL)
    ast = ASTForAudioClassification.from_pretrained(AST_MODEL).eval()
    id_by_name = {v.lower(): int(k) for k, v in ast.config.id2label.items()}
    ast_cols = {j: id_by_name[n] for j, n in enumerate(LABELS) if n in id_by_name}
    clap_proc = ClapProcessor.from_pretrained(CLAP_MODEL)
    clap = ClapModel.from_pretrained(CLAP_MODEL).eval()
    # Each label is scored against one shared negative prompt, not softmaxed against the other
    # labels, so instruments playing together can all pass the threshold.
    prompts = [f"the sound of {n}" for n in LABELS] + [NEGATIVE_PROMPT]

    probs = np.zeros((len(starts), len(LABELS)))
    with torch.no_grad():
        for i, (c16, c48) in enumerate(zip(chunks16, chunks48, strict=True)):
            logits = ast(**ast_fe(c16, sampling_rate=16000, return_tensors="pt")).logits[0]
            sig = torch.sigmoid(logits).numpy()
            inputs = clap_proc(text=prompts, audio=[c48], sampling_rate=48000,
                               return_tensors="pt", padding=True)  # fmt: skip
            logits_c = clap(**inputs).logits_per_audio[0]
            soft = torch.sigmoid(logits_c[:-1] - logits_c[-1]).numpy()
            for j in range(len(LABELS)):
                probs[i, j] = max(soft[j], sig[ast_cols[j]] if j in ast_cols else 0.0)
    return starts, probs, LABELS, f"{AST_MODEL} + {CLAP_MODEL}"
