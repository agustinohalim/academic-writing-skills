"""What one version of the manuscript holds that a presentation-only rewrite must keep: printed
numbers, citations, reference entries, table rows and headings, each as Unsur elements.

The body is research-integrity's manuscript_body.body_lines (before the reference list); numbers
come from number_provenance.printed_numbers, citations from claim_check.find_citations over the
body sentences (claim_strength.kalimat: table rows left out, since the table check owns them),
reference entries from verify_references.find_section and split_entries.
"""

from typing import NamedTuple

import verify_references as vr
from claim_check import find_citations
from claim_strength import kalimat
from manuscript_body import body_lines
from number_provenance import plain_digits, printed_numbers
from verify_quotes import normal

from .selisih import Unsur


class Versi(NamedTuple):
    baris: list
    badan: list
    kalimat: list


def baca_versi(baris):
    return Versi(baris, body_lines(baris), kalimat(baris))


def angka(versi):
    return [Unsur(plain_digits(n.token) + ("%" if n.is_percent else ""), f"{n.token} (L{n.line})")
            for n in printed_numbers(versi.baris, versi.badan, min_integer=-1)]


def sitasi(versi):
    return [Unsur(kunci_sitasi(c), f"{c.text} (L{k.line})")
            for k in versi.kalimat for c in find_citations(k.text)]


def kunci_sitasi(rujukan):
    if rujukan.number is not None:
        return str(rujukan.number)
    return f"{vr.norm(rujukan.surname)} {rujukan.year}"


def pustaka(versi):
    bagian = vr.find_section("\n".join(versi.baris)) or []
    return [Unsur(vr.norm(entri), entri) for entri in vr.split_entries(bagian)]


def baris_tabel(versi):
    return [Unsur(normal(b.text), f"{b.text.strip()} (L{b.number})")
            for b in versi.badan if b.is_table]


def judul(versi):
    sebelum_pustaka = enumerate(versi.baris[:len(versi.badan)], 1)
    return [Unsur(normal(teks), f"{teks.strip()} (L{nomor})")
            for nomor, teks in sebelum_pustaka if vr.MD_HEADING.match(teks.strip())]
