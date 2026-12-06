"""One planted defect, and the two ways a planter makes one: replace a span inside a line, or append
a sentence to the last line of a paragraph. Neither adds or removes a line, so a line number in the
original is the same line in the planted copy.

A replaced span is recorded with up to KONTEKS_KATA words on each side (ganti_rentang), plus any
punctuation touching it, so the "before" and "after" of key.json name the spot rather than a bare
word such as "higher" that recurs across the manuscript, and "(p = 0.03)." keeps its words around
it. ganti_kata() is the whole-word swap that keeps the case of the word it replaces, shared by the
word-swapping planters; pilih_situs() is the seeded choice among them.
"""

import re
from typing import NamedTuple

KONTEKS_KATA = 3
KATA_KIRI = re.compile(rf"(?:\S+\s+){{0,{KONTEKS_KATA}}}\S*$")
KATA_KANAN = re.compile(rf"\S*(?:\s+\S+){{0,{KONTEKS_KATA}}}")


class Tanaman(NamedTuple):
    no: int
    seksi: str
    sebelum: str
    sesudah: str
    baris_baru: str


def pilih_situs(peta, calon, rng):
    """calon: (line, before, after) triples; None when there is none to choose."""
    return ganti_di(peta, *rng.choice(calon)) if calon else None


def ganti_di(peta, no, sebelum, sesudah):
    teks = peta.baris[no - 1]
    return Tanaman(no, peta.seksi[no - 1], sebelum, sesudah, teks.replace(sebelum, sesudah, 1))


def sisip_di(peta, no, kalimat):
    teks = peta.baris[no - 1].rstrip()
    return Tanaman(no, peta.seksi[no - 1], "", kalimat, f"{teks} {kalimat}")


def ganti_kata(teks, lama, baru):
    """(before, after) spans for swapping the first whole-word `lama`, or None when it is absent."""
    cocok = re.search(rf"\b{re.escape(lama)}\b", teks, re.IGNORECASE)
    if not cocok:
        return None
    return ganti_rentang(teks, cocok, ikut_huruf(cocok.group(0), baru))


def ganti_rentang(teks, cocok, pengganti):
    kiri = KATA_KIRI.search(teks[:cocok.start()]).group(0)
    kanan = KATA_KANAN.match(teks, cocok.end()).group(0)
    return kiri + cocok.group(0) + kanan, kiri + pengganti + kanan


def ikut_huruf(contoh, kata):
    if contoh.isupper() and len(contoh) > 1:
        return kata.upper()
    return kata[:1].upper() + kata[1:] if contoh[:1].isupper() else kata
