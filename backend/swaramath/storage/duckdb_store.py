"""DuckDB mirror of the JSON reports (the JSON stays the contract). storage extra, lazy import.

Holds numbers only: no audio, no file paths.
"""

from pathlib import Path

from swaramath.core.math.scoring import catalog

SCHEMA = Path(__file__).with_name("migrations.sql")
# Columns a pattern query may filter on, mapped to SQL. Values are always bound parameters.
FILTERS = {
    "min_entropy": "s.entropy_bits >= ?",
    "max_entropy": "s.entropy_bits <= ?",
    "min_bpm": "s.bpm >= ?",
    "max_bpm": "s.bpm <= ?",
    "raga": "s.top_raga = ?",
    "within_mask": "(s.bitmask & ?) = s.bitmask",  # song scale is a subset of this parent mask
    "has_notes": "(s.bitmask & ?) = ?",  # song contains all these pitch classes (bound twice)
    "instrument": "s.song_id IN (SELECT song_id FROM song_instruments WHERE name = ?)",
}


class Store:
    def __init__(self, path: Path | str = ":memory:"):
        import duckdb

        self.con = duckdb.connect(str(path))
        cols = self.con.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'raga_catalog'"
        ).fetchall()
        if cols and ("kind",) not in cols:  # pre-Phase 6 catalog: rebuilt from the JSON below
            self.con.execute("DROP TABLE raga_catalog")
        self.con.execute(SCHEMA.read_text())
        if self.con.execute("SELECT count(*) FROM raga_catalog").fetchone()[0] == 0:
            cat = catalog()
            rows = [
                ["raga", None, r["name"], r["tradition"], r["mask"], r.get("parent_thaat"),
                 r.get("parent_melakarta"), r.get("arohana"), r.get("avarohana"),
                 r.get("vadi"), r.get("samvadi")]
                for r in cat["ragas"]
            ] + [
                ["melakarta", m["number"], m["name"], "carnatic", m["mask"], None, None,
                 None, None, None, None]
                for m in cat["melakartas"]
            ] + [
                ["thaat", None, t["name"], "hindustani", t["mask"], None, t["melakarta"],
                 None, None, None, None]
                for t in cat["thaats"]
            ]  # fmt: skip
            self.con.executemany(
                "INSERT INTO raga_catalog VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows
            )

    def upsert(self, report: dict) -> None:
        meta, tonal = report["metadata"], report["tonal_analysis"]
        rhythm = report.get("rhythm_analysis", {})
        ragas = tonal["scale_candidates"]["ragas"]
        sid = meta["song_id"]
        self.con.execute("BEGIN")
        try:
            self._write(sid, meta, tonal, rhythm, ragas, report)
        except Exception:
            self.con.execute("ROLLBACK")  # never leave the shared connection mid-transaction
            raise
        self.con.execute("COMMIT")

    def _write(self, sid, meta, tonal, rhythm, ragas, report) -> None:
        for table in ("songs", "song_instruments", "song_sections"):
            self.con.execute(f"DELETE FROM {table} WHERE song_id = ?", [sid])
        self.con.execute(
            "INSERT INTO songs (song_id, title, duration_s, analysis_profile, tonic_hz,"
            " tonic_source, tonic_confidence, bitmask, entropy_bits, top_raga, top_raga_score,"
            " bpm, drift_cv, meter, pcd_12, shruti_22, schema_version, config_hash)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                sid,
                meta.get("title"),
                meta.get("duration_s"),
                meta.get("analysis_profile"),
                tonal["tonic"]["hz"],
                tonal["tonic"]["source"],
                tonal["tonic"]["confidence"],
                tonal["bitmask"],
                tonal["entropy_bits"],
                ragas[0]["name"] if ragas else None,
                ragas[0]["score"] if ragas else None,
                rhythm.get("bpm"),
                rhythm.get("drift_cv"),
                rhythm.get("meter"),
                tonal["pcd_12"],
                tonal["shruti_22_weights"],
                report.get("schema_version"),
                report.get("provenance", {}).get("config_hash"),
            ],  # fmt: skip
        )
        for inst in report.get("instruments", []):
            self.con.execute(
                "INSERT INTO song_instruments VALUES (?, ?, ?, ?, ?)",
                [sid, inst["name"], inst["source"], inst["mean_confidence"], inst["coverage"]],
            )
        for i, sec in enumerate(report.get("sections", [])):
            self.con.execute(
                "INSERT INTO song_sections VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    sid,
                    i,
                    sec["label"],
                    sec["start"],
                    sec["end"],
                    sec["bpm"],
                    sec["entropy_bits"],
                    sec["dominant_swaras"],
                    sec["instruments"],
                ],  # fmt: skip
            )

    def patterns(self, limit: int = 100, **filters) -> list[dict]:
        """Songs matching every given filter (keys from FILTERS), newest first."""
        unknown = set(filters) - set(FILTERS)
        if unknown:
            raise ValueError(f"unknown filters: {sorted(unknown)}")
        where, params = [], []
        for key, value in filters.items():
            if value is None:
                continue
            where.append(FILTERS[key])
            params += [value, value] if key == "has_notes" else [value]
        sql = (
            "SELECT s.song_id, s.title, s.tonic_hz, s.bitmask, s.entropy_bits, s.top_raga,"
            " s.top_raga_score, s.bpm FROM songs s"
            + (" WHERE " + " AND ".join(where) if where else "")
            + " ORDER BY s.updated_at DESC LIMIT ?"
        )
        cur = self.con.execute(sql, [*params, int(limit)])
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row, strict=True)) for row in cur.fetchall()]

    def compatible_parents(self, song_id: str, kind: str = "raga") -> list[str]:
        """Catalog entries (raga, melakarta or thaat) whose mask contains the song's scale:
        (song & parent) = song."""
        rows = self.con.execute(
            "SELECT r.name FROM raga_catalog r, songs s WHERE s.song_id = ? AND r.kind = ?"
            " AND (s.bitmask & r.mask) = s.bitmask ORDER BY r.name",
            [song_id, kind],
        ).fetchall()
        return [r[0] for r in rows]

    def delete(self, song_id: str) -> None:
        for table in ("songs", "song_instruments", "song_sections"):
            self.con.execute(f"DELETE FROM {table} WHERE song_id = ?", [song_id])
