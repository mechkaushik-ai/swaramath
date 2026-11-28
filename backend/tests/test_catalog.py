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
        # Ragas may exceed their parent only by using both forms of one swara (e.g. n and N).
        both_forms = any({a, a + 1} <= set(r["scale"]) for a in (1, 3, 5, 8, 10))
        assert r["within_parent"] or both_forms, r["name"]
        for phrase in (r["arohana"], r["avarohana"]):
            if phrase:
                assert {s % 12 for s in phrase} <= set(r["scale"]), r["name"]
