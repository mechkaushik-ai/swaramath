import csv
import io

import pytest

pytest.importorskip("duckdb")

from swaramath.analysis import tonal_analysis  # noqa: E402
from swaramath.storage import exporters  # noqa: E402
from swaramath.storage.duckdb_store import Store  # noqa: E402
from tests.fixtures import generate_synthetic as fx  # noqa: E402


def report(song_id, contour, bpm, instruments=("tanpura",)):
    tonal, _ = tonal_analysis(contour, tonic_hz=fx.SA_HZ)
    return {
        "schema_version": "1.0.0",
        "metadata": {
            "song_id": song_id,
            "title": song_id,
            "duration_s": 9.0,
            "stems_dir": "/home/someone/cache/x/stems",
        },  # fmt: skip
        "provenance": {"config_hash": "abc"},
        "tonal_analysis": tonal,
        "rhythm_analysis": {"bpm": bpm, "drift_cv": 0.0, "meter": 4},
        "instruments": [
            {"name": n, "source": "t", "mean_confidence": 0.9, "coverage": 1.0} for n in instruments
        ],
        "sections": [
            {
                "label": "A",
                "start": 0.0,
                "end": 9.0,
                "bpm": bpm,
                "entropy_bits": 2.0,
                "dominant_swaras": [0, 4],
                "instruments": list(instruments),
            }  # fmt: skip
        ],
        "artifacts": {"tdms": "/private/path"},
    }


@pytest.fixture
def store():
    s = Store()
    s.upsert(report("bhupali00000000", fx.bhupali(), 120.0))
    s.upsert(report("yaman0000000000", fx.yaman_phrase(), 80.0, ("tabla", "sitar")))
    return s


def test_upsert_replaces_rows(store):
    store.upsert(report("bhupali00000000", fx.bhupali(), 100.0))
    assert store.con.execute(
        "SELECT count(*), max(bpm) FROM songs WHERE bitmask = 661"
    ).fetchone() == (1, 100.0)
    assert store.con.execute("SELECT count(*) FROM song_sections").fetchone()[0] == 2


def test_pattern_filters(store):
    names = lambda rows: sorted(r["song_id"][:5] for r in rows)  # noqa: E731
    assert names(store.patterns(within_mask=2773)) == ["bhupa", "yaman"]  # both inside Kalyan
    assert names(store.patterns(has_notes=1 << 6)) == ["yaman"]  # tivra Ma
    assert names(store.patterns(min_bpm=100)) == ["bhupa"]
    assert names(store.patterns(instrument="sitar")) == ["yaman"]
    assert names(store.patterns(raga="Yaman", max_entropy=3.58)) == ["yaman"]
    with pytest.raises(ValueError):
        store.patterns(bpm="1; DROP TABLE songs")


def test_bitmask_subset_query_finds_parents(store):
    parents = store.compatible_parents("bhupali00000000")
    assert {"Bhupali", "Yaman", "Deshkar"} <= set(parents) and "Bhairavi" not in parents


def test_exporters_drop_paths_and_flatten_sections():
    r = report("bhupali00000000", fx.bhupali(), 120.0)
    r["tonal_analysis"]["tdms_path"] = "/home/someone/cache/x/tdms.npy"
    text = exporters.to_json(r)
    assert "/private/path" not in text and "/home/someone" not in text
    rows = list(csv.DictReader(io.StringIO(exporters.to_csv(r))))
    assert len(rows) == 1 and rows[0]["bitmask"] == "661" and rows[0]["instruments"] == "tanpura"


def test_catalog_has_ragas_melakartas_thaats(store):
    kinds = dict(
        store.con.execute("SELECT kind, count(*) FROM raga_catalog GROUP BY kind").fetchall()
    )
    assert kinds["melakarta"] == 72 and kinds["thaat"] == 10 and kinds["raga"] >= 50
    assert "Kalyan" in store.compatible_parents("yaman0000000000", kind="thaat")
    assert "Mechakalyani" in store.compatible_parents("yaman0000000000", kind="melakarta")


def test_failed_upsert_rolls_back(store):
    bad = report("bad0000000000000", fx.bhupali(), 120.0)
    bad["sections"] = [{"label": "A"}]  # missing keys -> KeyError mid-transaction
    with pytest.raises(KeyError):
        store.upsert(bad)
    assert store.patterns(raga="nothing") == []  # connection still usable
    assert (
        store.con.execute(
            "SELECT count(*) FROM songs WHERE song_id = 'bad0000000000000'"
        ).fetchone()[0]
        == 0
    )
