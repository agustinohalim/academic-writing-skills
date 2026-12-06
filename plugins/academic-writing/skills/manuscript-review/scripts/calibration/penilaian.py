"""Which planted defects the consolidated review caught.

A cluster of findings_final.json hits a defect when its verified line is within `jendela` lines of
the planted line, or its quote meets the planted text (kutipan.py: a shared run of whole words of
at least 20 characters holding a word the planting changed). A defect is counted once; its
Deteksi carries the roles of every cluster that hit it and the highest severity among them (none
when nothing hit).
"""

from collections import Counter
from typing import NamedTuple

from review_schema import RANK

from .kutipan import kutipan_bertemu


class Deteksi(NamedTuple):
    cacat: dict
    peran: list
    keparahan: str | None


def nilai(kunci, final, jendela):
    klaster = final.get("clusters") or []
    return [deteksi_cacat(cacat, klaster, jendela) for cacat in kunci["defects"]]


def deteksi_cacat(cacat, klaster, jendela):
    kena = [k for k in klaster if mengenai(cacat, k, jendela)]
    peran = sorted({p for k in kena for p in k["roles"]})
    keparahan = min((k["severity"] for k in kena), key=RANK.get, default=None)
    return Deteksi(cacat, peran, keparahan)


def mengenai(cacat, klaster, jendela):
    baris = klaster.get("line")
    dekat = baris is not None and abs(baris - cacat["line"]) <= jendela
    return dekat or kutipan_bertemu(klaster.get("quote") or "", cacat["before"], cacat["after"])


def terdeteksi(deteksi):
    return sum(1 for d in deteksi if d.peran)


def per_jenis(deteksi):
    """{type: (detected, planted)}, in the order the types first appear in the key."""
    hasil = {}
    for d in deteksi:
        kena, total = hasil.get(d.cacat["type"], (0, 0))
        hasil[d.cacat["type"]] = (kena + bool(d.peran), total + 1)
    return hasil


def per_peran(deteksi):
    return dict(Counter(p for d in deteksi for p in d.peran))
