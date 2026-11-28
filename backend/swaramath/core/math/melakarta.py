"""12-bit pitch-class bitmasks, the 72 Melakartas and the 10 Thaats.

Melakarta n (1..72): m = (n-1) // 36 picks Ma (5 or 6); chakra = ((n-1) % 36) // 6 picks the
Ri/Ga pair; (n-1) % 6 picks the Dha/Ni pair. Sa (0) and Pa (7) are always present.
"""

from collections.abc import Iterable

RI_GA = [(1, 2), (1, 3), (1, 4), (2, 3), (2, 4), (3, 4)]
DHA_NI = [(8, 9), (8, 10), (8, 11), (9, 10), (9, 11), (10, 11)]

MELAKARTA_NAMES = (
    "Kanakangi Ratnangi Ganamurthi Vanaspathi Manavathi Thanarupi Senavathi Hanumathodi "
    "Dhenuka Natakapriya Kokilapriya Rupavathi Gayakapriya Vakulabharanam Mayamalavagowla "
    "Chakravakam Suryakantham Hatakambari Jhankaradhwani Natabhairavi Keeravani Kharaharapriya "
    "Gowrimanohari Varunapriya Mararanjani Charukesi Sarasangi Harikambhoji "
    "Dheerasankarabharanam Naganandini Yagapriya Ragavardhini Gangeyabhushani Vagadheeswari "
    "Shulini Chalanata Salagam Jalarnavam Jhalavarali Navaneetham Pavani Raghupriya Gavambhodi "
    "Bhavapriya Shubhapantuvarali Shadvidamargini Suvarnangi Divyamani Dhavalambari "
    "Namanarayani Kamavardhini Ramapriya Gamanashrama Vishwambari Shamalangi Shanmukhapriya "
    "Simhendramadhyamam Hemavathi Dharmavathi Neethimathi Kanthamani Rishabhapriya Latangi "
    "Vachaspathi Mechakalyani Chitrambari Sucharitra Jyotiswarupini Dhatuvardhani "
    "Nasikabhushani Kosalam Rasikapriya"
).split()
assert len(MELAKARTA_NAMES) == 72


def bitmask(pitch_classes: Iterable[int]) -> int:
    """B = sum 2^k over distinct pitch classes k (taken mod 12)."""
    return sum(1 << k for k in {int(p) % 12 for p in pitch_classes})


def pitch_classes(mask: int) -> list[int]:
    return [k for k in range(12) if mask >> k & 1]


def is_subset(song_mask: int, parent_mask: int) -> bool:
    return song_mask & parent_mask == song_mask


def melakarta_scale(n: int) -> list[int]:
    if not 1 <= n <= 72:
        raise ValueError(f"Melakarta number must be 1..72, got {n}")
    i = n - 1
    ma = 5 if i < 36 else 6
    ri, ga = RI_GA[(i % 36) // 6]
    dha, ni = DHA_NI[i % 6]
    return [0, ri, ga, ma, 7, dha, ni]


def melakarta_number(scale: Iterable[int]) -> int | None:
    """Inverse of melakarta_scale; None when the set is not a Melakarta."""
    return MASK_TO_MELAKARTA.get(bitmask(scale))


MELAKARTAS: dict[int, dict] = {
    n: {
        "number": n,
        "name": MELAKARTA_NAMES[n - 1],
        "scale": melakarta_scale(n),
        "mask": bitmask(melakarta_scale(n)),
    }
    for n in range(1, 73)
}
MASK_TO_MELAKARTA = {m["mask"]: n for n, m in MELAKARTAS.items()}

THAATS: dict[str, dict] = {
    name: {"name": name, "scale": scale, "mask": bitmask(scale), "melakarta": mela}
    for name, scale, mela in [
        ("Bilawal", [0, 2, 4, 5, 7, 9, 11], 29),
        ("Kalyan", [0, 2, 4, 6, 7, 9, 11], 65),
        ("Khamaj", [0, 2, 4, 5, 7, 9, 10], 28),
        ("Kafi", [0, 2, 3, 5, 7, 9, 10], 22),
        ("Asavari", [0, 2, 3, 5, 7, 8, 10], 20),
        ("Bhairavi", [0, 1, 3, 5, 7, 8, 10], 8),
        ("Bhairav", [0, 1, 4, 5, 7, 8, 11], 15),
        ("Poorvi", [0, 1, 4, 6, 7, 8, 11], 51),
        ("Marwa", [0, 1, 4, 6, 7, 9, 11], 53),
        ("Todi", [0, 1, 3, 6, 7, 8, 11], 45),
    ]
}


def compatible_melakartas(song_mask: int) -> list[int]:
    return [n for n, m in MELAKARTAS.items() if is_subset(song_mask, m["mask"])]


def compatible_thaats(song_mask: int) -> list[str]:
    return [name for name, t in THAATS.items() if is_subset(song_mask, t["mask"])]
