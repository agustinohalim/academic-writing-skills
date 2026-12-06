"""All measures of one text: sentence and paragraph length, lexical rates, marker words, citation
style, and passive share. Citation patterns are check_manuscript_en's, so both checkers read a
citation the same way. A share with nothing to divide (narrative share without citations) is left
out rather than set to zero, so the comparison skips it."""

import statistics
from typing import NamedTuple

import check_manuscript_en as cm
from claim_check import Sentence

from .laju import PenandaKata, laju_leksikon, penanda
from .leksikon import LEKSIKON, Leksikon
from .teks import Prosa, daftar_kata

KALIMAT_PANJANG = 35
KALIMAT_PENDEK = 8
JUMLAH_KALIMAT = "jumlah_kalimat"
PANJANG_RATA = "panjang_rata"
PANJANG_SD = "panjang_sd"
PANJANG_CV = "panjang_cv"
PORSI_PANJANG = "porsi_panjang"
PORSI_PENDEK = "porsi_pendek"
PARAGRAF_RATA = "paragraf_rata"
PARAGRAF_SD = "paragraf_sd"
SITASI_NARASI = "sitasi_narasi"
SITASI_KURUNG = "sitasi_kurung"
PORSI_NARASI = "porsi_narasi"
PORSI_PASIF = "porsi_pasif"


class Ukuran(NamedTuple):
    kata: int
    angka: dict[str, float]
    penanda: dict[str, PenandaKata]


def ukur(prosa: Prosa, bahasa: str) -> Ukuran:
    leksikon = LEKSIKON[bahasa]
    kata = sum(len(daftar_kata(satu.text)) for satu in prosa.kalimat)
    angka = {**ukuran_kalimat(prosa.kalimat), **ukuran_paragraf(prosa.kalimat_per_paragraf),
             **laju_leksikon(prosa.kalimat, leksikon, kata), **gaya_sitasi(prosa.kalimat),
             **porsi_pasif(prosa.kalimat, leksikon)}
    return Ukuran(kata, angka, penanda(prosa.kalimat, leksikon, kata))


def ukuran_kalimat(kalimat: list[Sentence]) -> dict[str, float]:
    panjang = [len(daftar_kata(satu.text)) for satu in kalimat]
    rata, sd = rata_sd(panjang)
    return {JUMLAH_KALIMAT: len(panjang), PANJANG_RATA: rata, PANJANG_SD: sd,
            PANJANG_CV: sd / rata if rata else 0.0,
            PORSI_PANJANG: porsi(sum(n > KALIMAT_PANJANG for n in panjang), len(panjang)),
            PORSI_PENDEK: porsi(sum(n < KALIMAT_PENDEK for n in panjang), len(panjang))}


def ukuran_paragraf(kalimat_per_paragraf: list[int]) -> dict[str, float]:
    rata, sd = rata_sd(kalimat_per_paragraf)
    return {PARAGRAF_RATA: rata, PARAGRAF_SD: sd}


def gaya_sitasi(kalimat: list[Sentence]) -> dict[str, float]:
    per_kalimat = [sitasi_kalimat(satu.text) for satu in kalimat]
    narasi = sum(jumlah_narasi for jumlah_narasi, _ in per_kalimat)
    kurung = sum(jumlah_kurung for _, jumlah_kurung in per_kalimat)
    gaya = {SITASI_NARASI: narasi, SITASI_KURUNG: kurung}
    if narasi + kurung:
        gaya[PORSI_NARASI] = porsi(narasi, narasi + kurung)
    return gaya


def sitasi_kalimat(teks: str) -> tuple[int, int]:
    narasi = [cocok.span() for cocok in cm.SITASI_NARASI.finditer(teks)]
    kurung = [cocok for cocok in cm.SITASI_KURUNG.finditer(teks)
              if not any(awal <= cocok.start() < akhir for awal, akhir in narasi)]
    nomor = [cocok for cocok in cm.KURUNG_NOMOR.finditer(teks) if cm.nomor_sitasi(cocok.group(0))]
    return len(narasi), len(kurung) + len(nomor)


def porsi_pasif(kalimat: list[Sentence], leksikon: Leksikon) -> dict[str, float]:
    pasif = sum(bool(leksikon.pasif.search(satu.text)) for satu in kalimat)
    return {PORSI_PASIF: porsi(pasif, len(kalimat))}


def rata_sd(nilai: list[int]) -> tuple[float, float]:
    if not nilai:
        return 0.0, 0.0
    return statistics.fmean(nilai), statistics.pstdev(nilai)


def porsi(bagian: int, total: int) -> float:
    return bagian / total if total else 0.0
