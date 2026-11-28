"""JSON and CSV export of a report (numbers only; artifact paths are dropped)."""

import csv
import io
import json


def public(report: dict) -> dict:
    """Copy without absolute paths (they can contain the username): artifacts dropped,
    stems_dir and tdms_path reduced to cache-relative names."""
    out = {k: v for k, v in report.items() if k != "artifacts"}
    if "metadata" in out:
        out["metadata"] = out["metadata"] | {
            "stems_dir": "stems" if out["metadata"].get("stems_dir") else None
        }
    if "tonal_analysis" in out and "tdms_path" in out["tonal_analysis"]:
        out["tonal_analysis"] = out["tonal_analysis"] | {"tdms_path": "tdms.npy"}
    return out


def to_json(report: dict) -> str:
    return json.dumps(public(report), indent=2)


def to_csv(report: dict) -> str:
    """One row per section with the song-level numbers repeated (spreadsheet friendly)."""
    meta, tonal = report["metadata"], report["tonal_analysis"]
    rhythm = report.get("rhythm_analysis", {})
    ragas = tonal["scale_candidates"]["ragas"]
    song = {
        "song_id": meta["song_id"],
        "title": meta.get("title"),
        "tonic_hz": tonal["tonic"]["hz"],
        "bitmask": tonal["bitmask"],
        "entropy_bits": tonal["entropy_bits"],
        "top_raga": ragas[0]["name"] if ragas else "",
        "bpm": rhythm.get("bpm"),
    }
    sections = report.get("sections") or [{}]
    buf = io.StringIO()
    fields = [*song, "section", "start", "end", "section_bpm", "dominant_swaras", "instruments"]
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    for sec in sections:
        writer.writerow(
            song
            | {
                "section": sec.get("label", ""),
                "start": sec.get("start", ""),
                "end": sec.get("end", ""),
                "section_bpm": sec.get("bpm", ""),
                "dominant_swaras": " ".join(map(str, sec.get("dominant_swaras", []))),
                "instruments": " ".join(sec.get("instruments", [])),
            }
        )
    return buf.getvalue()
