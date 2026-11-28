"""Phase 2 quick demo: upload a song, see raw features and listen to stems. Local only.

    cd backend
    uv run --extra features --extra separation --extra demo python ../demo/gradio_app.py

Removed once the React workbench lands (Phase 6).
"""

from pathlib import Path

import gradio as gr
import matplotlib.pyplot as plt
import numpy as np

from swaramath import pipeline
from swaramath.extractors.demucs_sep import STEMS

PITCH_CLASSES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def analyze(audio_path: str, separate: bool):
    report = pipeline.run(Path(audio_path), separate=separate)
    chroma = np.load(report["artifacts"]["features"])["mix_chroma"]
    hop_s = 1024 / pipeline.SR
    fig, ax = plt.subplots(figsize=(10, 3))
    extent = [0, chroma.shape[1] * hop_s, -0.5, 11.5]
    ax.imshow(chroma, aspect="auto", origin="lower", extent=extent)
    ax.set_yticks(range(12), PITCH_CLASSES)  # absolute pitch until the tonic lands in Phase 3
    ax.set_xlabel("seconds")
    ax.set_title("Mix chroma")
    fig.tight_layout()
    stems_dir = report["metadata"]["stems_dir"]
    stems = [str(Path(stems_dir) / f"{s}.flac") if stems_dir else None for s in STEMS]
    return fig, report, *stems


with gr.Blocks(title="SwaraMath demo") as app:
    gr.Markdown("# SwaraMath\nAudio stays on this machine. Separation takes minutes on CPU.")
    with gr.Row():
        audio = gr.Audio(type="filepath", label="Song")
        separate = gr.Checkbox(value=True, label="Separate stems (Demucs)")
    run = gr.Button("Analyze")
    plot = gr.Plot(label="Chroma")
    report = gr.JSON(label="Report")
    with gr.Row():
        stem_players = [gr.Audio(label=s, type="filepath") for s in STEMS]
    run.click(analyze, [audio, separate], [plot, report, *stem_players])

if __name__ == "__main__":
    app.launch(server_name="127.0.0.1")
