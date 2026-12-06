"""A sample or draft file as prose: sentences with their line numbers and sentences per paragraph,
without headings, tables, code blocks, blockquotes, HTML comments, captions, or the reference
list; a sample without Markdown structure also loses headers, page numbers, and table cells
(teks_polos). A file that cannot be read or written, or a sample or draft with no prose, raises
BerkasTakTerpakai naming the file."""

import os
import re
import tempfile
import zipfile
from typing import NamedTuple
from xml.etree.ElementTree import ParseError

import verify_references as vr
from claim_check import ClaimInputError, Sentence, read_source, split_sentences
from manuscript_body import BodyLine, body_lines
from periksa_gaya import PAGAR

from .errors import BerkasTakTerpakai
from .teks_polos import baris_prosa, kalimat_prosa

GAGAL_BACA = (OSError, UnicodeDecodeError, zipfile.BadZipFile, KeyError, ParseError,
              ClaimInputError)
PDF_TERBACA = "found"
KETERANGAN = re.compile(r"^\s*[*_]*(?:Figure|Fig\.|Table|Gambar|Tabel)\s+\d+")
KATA = re.compile(r"\w+(?:[-'’]\w+)*")


class Prosa(NamedTuple):
    kalimat: list[Sentence]
    kalimat_per_paragraf: list[int]


def prosa_berkas(jalur: str) -> Prosa:
    prosa = prosa_dari(muat_teks(jalur), polos=not jalur.lower().endswith(".md"))
    if not any(daftar_kata(satu.text) for satu in prosa.kalimat):
        raise BerkasTakTerpakai(f"{jalur}: no prose left once headings, tables, code, captions, "
                                "and references are removed")
    return prosa


def muat_teks(jalur: str) -> str:
    pemuat = PEMUAT.get(os.path.splitext(jalur)[1].lower())
    if pemuat is None:
        raise BerkasTakTerpakai(f"{jalur}: unknown extension; use {', '.join(PEMUAT)}")
    try:
        return pemuat(jalur)
    except GAGAL_BACA as galat:
        raise BerkasTakTerpakai(f"cannot read {jalur}: {galat}") from galat


def tulis_teks(jalur: str, isi: str) -> None:
    try:
        with open(jalur, "w", encoding="utf-8") as berkas:
            berkas.write(isi)
    except OSError as galat:
        raise BerkasTakTerpakai(f"--out: cannot write {jalur}: {galat}") from galat


def baca_polos(jalur: str) -> str:
    with open(jalur, encoding="utf-8") as berkas:
        return berkas.read()


def baca_pdf(jalur: str) -> str:
    with tempfile.TemporaryDirectory() as folder_teks:
        sumber = read_source(jalur, folder_teks)
    if sumber.status != PDF_TERBACA:
        raise BerkasTakTerpakai(f"{jalur}: {sumber.message}")
    return "\n".join(sumber.pages)


PEMUAT = {".md": baca_polos, ".txt": baca_polos, ".docx": vr.docx_text, ".pdf": baca_pdf}


def prosa_dari(teks: str, polos: bool = False) -> Prosa:
    badan = baris_bersih(teks.splitlines())
    if polos:
        badan = baris_prosa(badan)
    kalimat_paragraf = [split_sentences(isi) for isi in paragraf(badan)]
    if polos:
        kalimat_paragraf = [kalimat_prosa(kelompok) for kelompok in kalimat_paragraf]
    kalimat = [satu for kelompok in kalimat_paragraf for satu in kelompok]
    return Prosa(kalimat, [len(kelompok) for kelompok in kalimat_paragraf])


def baris_bersih(baris: list[str]) -> list[BodyLine]:
    bersih, dalam_kode = [], False
    for badan in body_lines(baris):
        pagar = bool(PAGAR.match(badan.text))
        dalam_kode = dalam_kode != pagar
        buang = pagar or dalam_kode or badan.is_table or bool(KETERANGAN.match(badan.text))
        bersih.append(badan._replace(text="") if buang else badan)
    return bersih


def paragraf(badan: list[BodyLine]) -> list[list[BodyLine]]:
    kelompok: list[list[BodyLine]] = [[]]
    for baris in badan:
        if baris.text.strip():
            kelompok[-1].append(baris)
        elif kelompok[-1]:
            kelompok.append([])
    return [isi for isi in kelompok if isi]


def daftar_kata(teks: str) -> list[str]:
    return KATA.findall(teks)
