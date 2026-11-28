import json

from swaramath.core.knowledge import generate_catalog
from swaramath.core.math.melakarta import bitmask


def test_committed_catalog_matches_generator():
    committed = json.loads(generate_catalog.OUT.read_text())
    assert committed == json.loads(json.dumps(generate_catalog.build()))


def test_catalog_contents():
    cat = generate_catalog.build()
    assert len(cat["melakartas"]) == 72
    assert len(cat["thaats"]) == 10
    ragas = {r["name"]: r for r in cat["ragas"]}
    assert len(ragas) == len(cat["ragas"]) >= 50
    assert ragas["Yaman"]["mask"] == 2773
    assert ragas["Bhupali"]["mask"] == 661
    for r in ragas.values():
        assert r["mask"] == bitmask(r["scale"])
        assert 0 in r["scale"]
        # Notes outside the parent must be the other form of a swara the parent has (e.g. N
        # beside n). Pairs: r/R, g/G, m/M, d/D, n/N.
        parent = set(generate_catalog.parent_scale(r["parent_thaat"] or r["parent_melakarta"]))
        twin = {1: 2, 2: 1, 3: 4, 4: 3, 5: 6, 6: 5, 8: 9, 9: 8, 10: 11, 11: 10}
        extra = set(r["scale"]) - parent
        assert all(twin.get(x) in parent and twin.get(x) in r["scale"] for x in extra), r["name"]
        for phrase in (r["arohana"], r["avarohana"]):
            if phrase:
                assert {s % 12 for s in phrase} <= set(r["scale"]), r["name"]
