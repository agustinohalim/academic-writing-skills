"""Plant up to `jumlah` defects of the chosen types into a manuscript's lines.

Types are tried in an order drawn from the given random.Random, each at most once, and at most one
defect lands on a line (each planted line is marked used in the map before the next type looks for
a site). A type without a site is recorded, not an error; types left untried because the count was
reached are not.
"""

from typing import NamedTuple

from .cacat import KATALOG, petakan, tandai


class HasilTanam(NamedTuple):
    baris: list
    tanaman: list
    tanpa_situs: list


def tanam_cacat(baris, daftar_jenis, jumlah, rng):
    urutan = list(daftar_jenis)
    rng.shuffle(urutan)
    peta, tanaman, tanpa_situs = petakan(baris), [], []
    for jenis in urutan:
        if len(tanaman) == jumlah:
            break
        hasil = KATALOG[jenis](peta, rng)
        if hasil is None:
            tanpa_situs.append(jenis)
            continue
        tanaman.append((jenis, hasil))
        peta = tandai(peta, hasil.no, hasil.baris_baru)
    return HasilTanam(peta.baris, tanaman, tanpa_situs)
