"""The manuscript as the defect planters see it.

For each line: its current text, the section keyword it falls under (one of KATA_SEKSI, matched in
the heading titles prepare_review.bagian finds; a heading without a keyword inherits the keyword of
the heading above it, so "### 3.1 Accuracy" under "## 3. Results" is Results; None outside them),
and whether it is plantable prose: a body line before the references that is not a heading,
blockquote, HTML comment or table row (research-integrity's manuscript_body.body_lines), and not
planted yet. Line numbers are 1-based, as in key.json.
"""

from typing import NamedTuple

from manuscript_body import body_lines
from prepare_review import bagian

KATA_SEKSI = ("abstract", "method", "result", "discussion", "conclusion")


class PetaNaskah(NamedTuple):
    baris: list
    seksi: list
    layak: list


def petakan(baris):
    return PetaNaskah(list(baris), seksi_per_baris(baris), baris_layak(baris))


def seksi_per_baris(baris):
    seksi, induk = [None] * len(baris), []
    for judul in bagian(baris):
        while induk and induk[-1][0] >= judul["level"]:
            induk.pop()
        kunci = seksi_judul(judul["title"]) or (induk[-1][1] if induk else None)
        induk.append((judul["level"], kunci))
        seksi[judul["start"] - 1:judul["end"]] = [kunci] * (judul["end"] - judul["start"] + 1)
    return seksi


def seksi_judul(judul):
    """The first KATA_SEKSI keyword in a heading title: "Results and Discussion" is Results."""
    huruf_kecil = judul.lower()
    return next((kunci for kunci in KATA_SEKSI if kunci in huruf_kecil), None)


def baris_layak(baris):
    layak = [False] * len(baris)
    for badan in body_lines(baris):
        layak[badan.number - 1] = bool(badan.text.strip()) and not badan.is_table
    return layak


def situs(peta, *seksi):
    return [no for no, (kunci, boleh) in enumerate(zip(peta.seksi, peta.layak), 1)
            if boleh and kunci in seksi]


def akhir_paragraf(peta, seksi):
    return [no for no in situs(peta, seksi)
            if no == len(peta.baris) or batas_paragraf(peta.baris[no])]


def teks_paragraf(peta, no):
    awal = no
    while awal > 1 and not batas_paragraf(peta.baris[awal - 2]):
        awal -= 1
    return " ".join(peta.baris[awal - 1:no])


def batas_paragraf(teks):
    return not teks.strip() or teks.lstrip().startswith("#")


def tandai(peta, no, teks):
    baris, layak = list(peta.baris), list(peta.layak)
    baris[no - 1], layak[no - 1] = teks, False
    return PetaNaskah(baris, peta.seksi, layak)
