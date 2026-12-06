"""Lexical rates per 1000 words (hedges, boosters, transition openers, reporting verbs, first
person, em dashes) and machine-prose marker words with the lines they occur on."""

import re
from typing import NamedTuple

from claim_check import Sentence

from .leksikon import Leksikon

PISAH = "—"
PENANDA_AWAL_KALIMAT = "*_ "
LAJU_RAGU = "laju_ragu"
LAJU_PENGUAT = "laju_penguat"
LAJU_TRANSISI = "laju_transisi"
LAJU_VERBA_LAPOR = "laju_verba_lapor"
LAJU_ORANG_PERTAMA = "laju_orang_pertama"
LAJU_PISAH = "laju_pisah"
KUNCI_LAJU = (LAJU_RAGU, LAJU_PENGUAT, LAJU_TRANSISI, LAJU_VERBA_LAPOR, LAJU_ORANG_PERTAMA,
              LAJU_PISAH)


class PenandaKata(NamedTuple):
    jumlah: int
    per_seribu: float
    baris: list[int]


def laju_leksikon(kalimat: list[Sentence], leksikon: Leksikon, kata: int) -> dict[str, float]:
    teks = " ".join(satu.text for satu in kalimat)
    jumlah = {
        LAJU_RAGU: hitung(teks, leksikon.ragu),
        LAJU_PENGUAT: hitung(teks, leksikon.penguat),
        LAJU_TRANSISI: hitung_pembuka(kalimat, leksikon.transisi),
        LAJU_VERBA_LAPOR: hitung(teks, leksikon.verba_lapor),
        LAJU_ORANG_PERTAMA: hitung(teks, leksikon.orang_pertama),
        LAJU_PISAH: teks.count(PISAH),
    }
    return {kunci: per_seribu(nilai, kata) for kunci, nilai in jumlah.items()}


def penanda(kalimat: list[Sentence], leksikon: Leksikon, kata: int) -> dict[str, PenandaKata]:
    return {label: penanda_kata(kalimat, pola, kata) for label, pola in leksikon.penanda.items()}


def penanda_kata(kalimat: list[Sentence], pola: re.Pattern[str], kata: int) -> PenandaKata:
    per_kalimat = [(satu.line, len(pola.findall(satu.text))) for satu in kalimat]
    jumlah = sum(kemunculan for _, kemunculan in per_kalimat)
    baris = sorted({nomor for nomor, kemunculan in per_kalimat if kemunculan})
    return PenandaKata(jumlah, per_seribu(jumlah, kata), baris)


def hitung(teks: str, frasa: tuple[str, ...]) -> int:
    return sum(len(re.findall(rf"\b{re.escape(satu)}\b", teks, peka_huruf(satu)))
               for satu in frasa)


def peka_huruf(frasa: str) -> re.RegexFlag:
    return re.IGNORECASE if frasa == frasa.lower() else re.RegexFlag(0)


def hitung_pembuka(kalimat: list[Sentence], pembuka: tuple[str, ...]) -> int:
    return sum(satu.text.lstrip(PENANDA_AWAL_KALIMAT).startswith(pembuka) for satu in kalimat)


def per_seribu(jumlah: int, kata: int) -> float:
    return 1000 * jumlah / kata if kata else 0.0
