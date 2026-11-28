"""Generate ragas_catalog.json: 72 Melakartas, 10 Thaats and a starter set of ragas.

    uv run python -m swaramath.core.knowledge.generate_catalog

Melakartas and Thaats are derived from core/math/melakarta.py, so they are exact.
Raga entries are textbook defaults (scale, parent, and where widely agreed, arohana/avarohana
and vadi/samvadi) with `curated: false`; Phase 3/7 replaces or extends them with profiles
learned from Saraga. Swaras are semitones from Sa: negative = lower octave, 12 = upper Sa.
"""

import json
from pathlib import Path

from swaramath.core.math.melakarta import MELAKARTAS, THAATS, bitmask

OUT = Path(__file__).with_name("ragas_catalog.json")
SCHEMA_VERSION = "1.0.0"

# name, tradition, scale, parent (Thaat name or Melakarta number), arohana, avarohana, vadi, samvadi
RAGAS: list[tuple] = [
    # Hindustani
    ("Yaman", "hindustani", [0, 2, 4, 6, 7, 9, 11], "Kalyan",
     [-1, 2, 4, 6, 9, 11, 12], [12, 11, 9, 7, 6, 4, 2, 0], 4, 11),
    ("Bhupali", "hindustani", [0, 2, 4, 7, 9], "Kalyan",
     [0, 2, 4, 7, 9, 12], [12, 9, 7, 4, 2, 0], 4, 9),
    ("Shuddha Kalyan", "hindustani", [0, 2, 4, 6, 7, 9, 11], "Kalyan",
     [0, 2, 4, 7, 9, 12], [12, 11, 9, 7, 6, 4, 2, 0], 4, 9),
    ("Hindol", "hindustani", [0, 4, 6, 9, 11], "Kalyan",
     [0, 4, 6, 9, 11, 12], [12, 11, 9, 6, 4, 0], 9, 4),
    ("Kedar", "hindustani", [0, 2, 4, 5, 6, 7, 9, 11], "Kalyan", None, None, 5, 0),
    ("Hameer", "hindustani", [0, 2, 4, 5, 6, 7, 9, 11], "Kalyan", None, None, 9, 4),
    ("Kamod", "hindustani", [0, 2, 4, 5, 6, 7, 9, 11], "Kalyan", None, None, 7, 2),
    ("Bilawal", "hindustani", [0, 2, 4, 5, 7, 9, 11], "Bilawal",
     [0, 2, 4, 5, 7, 9, 11, 12], [12, 11, 9, 7, 5, 4, 2, 0], 9, 4),
    ("Durga", "hindustani", [0, 2, 5, 7, 9], "Bilawal",
     [0, 2, 5, 7, 9, 12], [12, 9, 7, 5, 2, 0], None, None),
    ("Deshkar", "hindustani", [0, 2, 4, 7, 9], "Bilawal", None, None, 9, 4),
    ("Bihag", "hindustani", [0, 2, 4, 5, 6, 7, 9, 11], "Bilawal",
     [-1, 0, 4, 5, 7, 11, 12], [12, 11, 9, 7, 6, 7, 4, 5, 4, 2, 0], 4, 11),
    ("Khamaj", "hindustani", [0, 2, 4, 5, 7, 9, 10, 11], "Khamaj",
     [0, 4, 5, 7, 9, 11, 12], [12, 10, 9, 7, 5, 4, 2, 0], 4, 11),
    ("Desh", "hindustani", [0, 2, 4, 5, 7, 9, 10, 11], "Khamaj",
     [0, 2, 5, 7, 11, 12], [12, 10, 9, 7, 5, 4, 2, 0], 2, 7),
    ("Tilak Kamod", "hindustani", [0, 2, 4, 5, 7, 9, 10, 11], "Khamaj", None, None, 2, 7),
    ("Kafi", "hindustani", [0, 2, 3, 5, 7, 9, 10], "Kafi",
     [0, 2, 3, 5, 7, 9, 10, 12], [12, 10, 9, 7, 5, 3, 2, 0], 7, 0),
    ("Bageshri", "hindustani", [0, 2, 3, 5, 7, 9, 10], "Kafi",
     [0, 3, 5, 9, 10, 12], [12, 10, 9, 5, 3, 2, 0], 5, 0),
    ("Bhimpalasi", "hindustani", [0, 2, 3, 5, 7, 9, 10], "Kafi",
     [-2, 0, 3, 5, 7, 10, 12], [12, 10, 9, 7, 5, 3, 2, 0], 5, 0),
    ("Brindavani Sarang", "hindustani", [0, 2, 5, 7, 10, 11], "Kafi",
     [0, 2, 5, 7, 11, 12], [12, 10, 7, 5, 2, 0], 2, 7),
    ("Megh", "hindustani", [0, 2, 5, 7, 10], "Kafi", None, None, 2, 7),
    ("Asavari", "hindustani", [0, 2, 3, 5, 7, 8, 10], "Asavari",
     [0, 2, 5, 7, 8, 12], [12, 10, 8, 7, 5, 3, 2, 0], 8, 3),
    ("Jaunpuri", "hindustani", [0, 2, 3, 5, 7, 8, 10], "Asavari",
     [0, 2, 5, 7, 8, 10, 12], [12, 10, 8, 7, 5, 3, 2, 0], 8, 3),
    ("Darbari Kanada", "hindustani", [0, 2, 3, 5, 7, 8, 10], "Asavari", None, None, 2, 7),
    ("Bhairavi", "hindustani", [0, 1, 3, 5, 7, 8, 10], "Bhairavi",
     [0, 1, 3, 5, 7, 8, 10, 12], [12, 10, 8, 7, 5, 3, 1, 0], 5, 0),
    ("Malkauns", "hindustani", [0, 3, 5, 8, 10], "Bhairavi",
     [0, 3, 5, 8, 10, 12], [12, 10, 8, 5, 3, 0], 5, 0),
    ("Bhairav", "hindustani", [0, 1, 4, 5, 7, 8, 11], "Bhairav",
     [0, 1, 4, 5, 7, 8, 11, 12], [12, 11, 8, 7, 5, 4, 1, 0], 8, 1),
    ("Ahir Bhairav", "hindustani", [0, 1, 4, 5, 7, 9, 10], 16, None, None, 5, 0),
    ("Poorvi", "hindustani", [0, 1, 4, 5, 6, 7, 8, 11], "Poorvi", None, None, 4, 11),
    ("Shree", "hindustani", [0, 1, 4, 6, 7, 8, 11], "Poorvi", None, None, 1, 7),
    ("Puriya Dhanashree", "hindustani", [0, 1, 4, 6, 7, 8, 11], "Poorvi", None, None, 7, 1),
    ("Marwa", "hindustani", [0, 1, 4, 6, 9, 11], "Marwa",
     [0, 1, 4, 6, 9, 11, 12], [12, 11, 9, 6, 4, 1, 0], 1, 9),
    ("Puriya", "hindustani", [0, 1, 4, 6, 9, 11], "Marwa", None, None, 4, 11),
    ("Sohini", "hindustani", [0, 1, 4, 6, 9, 11], "Marwa", None, None, 9, 4),
    ("Lalit", "hindustani", [0, 1, 4, 5, 6, 8, 11], "Poorvi", None, None, 5, 0),
    ("Miyan ki Todi", "hindustani", [0, 1, 3, 6, 7, 8, 11], "Todi", None, None, 8, 3),
    ("Multani", "hindustani", [0, 1, 3, 6, 7, 8, 11], "Todi", None, None, 7, 0),
    # Carnatic (vadi/samvadi are a Hindustani concept; left empty)
    ("Shankarabharanam", "carnatic", MELAKARTAS[29]["scale"], 29, None, None, None, None),
    ("Kalyani", "carnatic", MELAKARTAS[65]["scale"], 65, None, None, None, None),
    ("Kharaharapriya", "carnatic", MELAKARTAS[22]["scale"], 22, None, None, None, None),
    ("Hanumatodi", "carnatic", MELAKARTAS[8]["scale"], 8, None, None, None, None),
    ("Mayamalavagowla", "carnatic", MELAKARTAS[15]["scale"], 15, None, None, None, None),
    ("Keeravani", "carnatic", MELAKARTAS[21]["scale"], 21, None, None, None, None),
    ("Shanmukhapriya", "carnatic", MELAKARTAS[56]["scale"], 56, None, None, None, None),
    ("Charukesi", "carnatic", MELAKARTAS[26]["scale"], 26, None, None, None, None),
    ("Simhendramadhyamam", "carnatic", MELAKARTAS[57]["scale"], 57, None, None, None, None),
    ("Harikambhoji", "carnatic", MELAKARTAS[28]["scale"], 28, None, None, None, None),
    ("Natabhairavi", "carnatic", MELAKARTAS[20]["scale"], 20, None, None, None, None),
    ("Mohanam", "carnatic", [0, 2, 4, 7, 9], 28,
     [0, 2, 4, 7, 9, 12], [12, 9, 7, 4, 2, 0], None, None),
    ("Hamsadhwani", "carnatic", [0, 2, 4, 7, 11], 29,
     [0, 2, 4, 7, 11, 12], [12, 11, 7, 4, 2, 0], None, None),
    ("Abhogi", "carnatic", [0, 2, 3, 5, 9], 22,
     [0, 2, 3, 5, 9, 12], [12, 9, 5, 3, 2, 0], None, None),
    ("Hindolam", "carnatic", [0, 3, 5, 8, 10], 20,
     [0, 3, 5, 8, 10, 12], [12, 10, 8, 5, 3, 0], None, None),
    ("Madhyamavati", "carnatic", [0, 2, 5, 7, 10], 22,
     [0, 2, 5, 7, 10, 12], [12, 10, 7, 5, 2, 0], None, None),
    ("Shuddha Saveri", "carnatic", [0, 2, 5, 7, 9], 29,
     [0, 2, 5, 7, 9, 12], [12, 9, 7, 5, 2, 0], None, None),
    ("Bilahari", "carnatic", [0, 2, 4, 5, 7, 9, 11], 29,
     [0, 2, 4, 7, 9, 12], [12, 11, 9, 7, 5, 4, 2, 0], None, None),
    ("Saveri", "carnatic", [0, 1, 4, 5, 7, 8, 11], 15,
     [0, 1, 5, 7, 8, 12], [12, 11, 8, 7, 5, 4, 1, 0], None, None),
]  # fmt: skip


def parent_scale(parent: str | int) -> list[int]:
    return THAATS[parent]["scale"] if isinstance(parent, str) else MELAKARTAS[parent]["scale"]


def parent_mask(parent: str | int) -> int:
    return bitmask(parent_scale(parent))


def build() -> dict:
    ragas = []
    for name, trad, scale, parent, aro, ava, vadi, samvadi in RAGAS:
        mask = bitmask(scale)
        ragas.append(
            {
                "name": name,
                "tradition": trad,
                "scale": sorted(scale),
                "mask": mask,
                "parent_thaat": parent if isinstance(parent, str) else None,
                "parent_melakarta": parent if isinstance(parent, int) else None,
                # 8-note ragas use both forms of one swara, so they can exceed the parent set.
                "within_parent": mask & parent_mask(parent) == mask,
                "arohana": aro,
                "avarohana": ava,
                "vadi": vadi,
                "samvadi": samvadi,
                "curated": False,
            }
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "melakartas": list(MELAKARTAS.values()),
        "thaats": list(THAATS.values()),
        "ragas": ragas,
    }


def main() -> None:
    OUT.write_text(json.dumps(build(), indent=1) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
