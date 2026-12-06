"""Prose lines of a sample without Markdown structure (.pdf, .docx, .txt): running headers, page
numbers, headings, keywords, and table cells are blanked, because they would count as very short
sentences. A line is prose when it holds at least three lowercase words; a shorter line ending a
sentence is kept when it continues the previous prose line (a sentence split by a page or column
break), and blank lines between such a pair are dropped so the sentence stays in one paragraph.
Run-in headings split off as sentences ("3.1.", "Dataset.") hold no lowercase word and are
dropped."""

import re

from claim_check import Sentence
from manuscript_body import BodyLine

KATA_KECIL_MIN = 3
KATA_KECIL = re.compile(r"(?<![\w-])[a-z]{2,}(?![\w-])")
AKHIR_KALIMAT = re.compile(r"[.?!:;][\"')\]’”]*\s*$")
KATA_KUNCI = re.compile(r"^\s*(?:Keywords?|Kata\s+kunci|Index\s+Terms)\b", re.I)


def baris_prosa(badan: list[BodyLine]) -> list[BodyLine]:
    hasil: list[BodyLine] = []
    terakhir = ""
    for baris in badan:
        if _prosa(baris.text, terakhir):
            hasil.append(baris)
            terakhir = baris.text
        elif not terakhir or AKHIR_KALIMAT.search(terakhir):
            hasil.append(baris._replace(text=""))
    return hasil


def kalimat_prosa(kalimat: list[Sentence]) -> list[Sentence]:
    return [satu for satu in kalimat if KATA_KECIL.search(satu.text)]


def _prosa(teks: str, terakhir: str) -> bool:
    if not teks.strip() or KATA_KUNCI.match(teks):
        return False
    kecil = len(KATA_KECIL.findall(teks))
    if kecil >= KATA_KECIL_MIN:
        return True
    menyambung = bool(terakhir) and not AKHIR_KALIMAT.search(terakhir)
    return menyambung and kecil >= 1 and bool(AKHIR_KALIMAT.search(teks))
