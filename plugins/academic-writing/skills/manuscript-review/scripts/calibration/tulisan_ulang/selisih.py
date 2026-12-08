"""How one check compares what the two versions hold: as a multiset (numbers, citations, reference
entries) or as a sequence (table rows, headings). Each element carries the key it is compared by and
the text the report shows for it (the token and its line in its own file).
"""

from collections import Counter
from typing import NamedTuple


class Unsur(NamedTuple):
    kunci: str
    tampil: str


class Cek(NamedTuple):
    nama: str
    lolos: bool
    rincian: list


def cek_himpunan(nama, asli, ulang):
    rincian = rincian_selisih(asli, ulang)
    return Cek(nama, not rincian, rincian)


def cek_urutan(nama, asli, ulang):
    if [u.kunci for u in asli] == [u.kunci for u in ulang]:
        return Cek(nama, True, [])
    rincian = rincian_selisih(asli, ulang) or [f"the same {nama} in a different order"]
    return Cek(nama, False, rincian)


def rincian_selisih(asli, ulang):
    return ([f"only in the original: {u.tampil}" for u in hanya_di(asli, ulang)]
            + [f"only in the rewrite: {u.tampil}" for u in hanya_di(ulang, asli)])


def hanya_di(a, b):
    """Elements of `a` left unmatched by `b`, counting repeats."""
    sisa = Counter(u.kunci for u in b)
    tak_berpasangan = []
    for unsur in a:
        if sisa[unsur.kunci]:
            sisa[unsur.kunci] -= 1
        else:
            tak_berpasangan.append(unsur)
    return tak_berpasangan
