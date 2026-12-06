"""The draft against the author's per-sample range: light findings only, each naming the draft
value, the range, and what a departure usually means; never a rewrite."""

from typing import NamedTuple

from .laju import (KUNCI_LAJU, LAJU_ORANG_PERTAMA, LAJU_PENGUAT, LAJU_PISAH, LAJU_RAGU,
                   LAJU_TRANSISI)
from .profil import Profil, Rentang
from .ukuran import (KALIMAT_PANJANG, KALIMAT_PENDEK, PANJANG_CV, PANJANG_RATA, PORSI_NARASI,
                     PORSI_PANJANG, PORSI_PASIF, PORSI_PENDEK, Ukuran)

PELEBARAN = 0.10
PELEBARAN_LAJU_MINIMUM = 0.5
BARIS_PENANDA_MAKS = 3
BAWAH, ATAS, LUAR = "bawah", "atas", "luar"


class Aturan(NamedTuple):
    kunci: str
    arah: str
    catatan: str
    bahasa: tuple[str, ...] = ("en", "id")


ATURAN = (
    Aturan(PANJANG_CV, BAWAH, "rhythm more uniform than your own writing"),
    Aturan(PANJANG_RATA, LUAR, "sentences longer or shorter on average than you usually write"),
    Aturan(PORSI_PANJANG, LUAR,
           f"more or fewer sentences over {KALIMAT_PANJANG} words than in your samples"),
    Aturan(PORSI_PENDEK, LUAR,
           f"more or fewer sentences under {KALIMAT_PENDEK} words than in your samples"),
    Aturan(LAJU_TRANSISI, ATAS, "more sentence-initial transitions than you use; often connective "
                                "padding"),
    Aturan(LAJU_RAGU, ATAS, "more hedging than in your own writing"),
    Aturan(LAJU_PENGUAT, ATAS, "more boosters than you use; claims may read stronger than you "
                               "usually state them"),
    Aturan(LAJU_PISAH, ATAS, "more em dashes than you use"),
    Aturan(LAJU_ORANG_PERTAMA, LUAR, "first person used more or less than you usually do"),
    Aturan(PORSI_NARASI, LUAR, "narrative and parenthetical citations balanced differently from "
                               "your own"),
    Aturan(PORSI_PASIF, LUAR, "passive voice used more or less than you usually do (approximate)",
           ("en",)),
)


class Temuan(NamedTuple):
    kunci: str
    draf: float
    batas: tuple[float, float]
    catatan: str


class TemuanPenanda(NamedTuple):
    kata: str
    jumlah: int
    baris: list[int]


def aturan_bahasa(bahasa: str) -> list[Aturan]:
    return [aturan for aturan in ATURAN if bahasa in aturan.bahasa]


def bandingkan(ukuran: Ukuran, profil: Profil) -> list[Temuan]:
    temuan = (temuan_aturan(aturan, ukuran, profil) for aturan in aturan_bahasa(profil.bahasa)
              if dapat_dibandingkan(aturan, ukuran, profil))
    return [satu for satu in temuan if satu is not None]


def dapat_dibandingkan(aturan: Aturan, ukuran: Ukuran, profil: Profil) -> bool:
    return aturan.kunci in ukuran.angka and aturan.kunci in profil.rentang


def temuan_aturan(aturan: Aturan, ukuran: Ukuran, profil: Profil) -> Temuan | None:
    nilai = ukuran.angka[aturan.kunci]
    batas = batas_lebar(aturan.kunci, profil.rentang[aturan.kunci])
    if not di_luar(aturan.arah, nilai, batas):
        return None
    return Temuan(aturan.kunci, nilai, batas, aturan.catatan)


def penanda_baru(ukuran: Ukuran, profil: Profil) -> list[TemuanPenanda]:
    dipakai = {kata for satu in profil.sampel for kata, laju in satu.penanda.items() if laju > 0}
    return [TemuanPenanda(kata, hitungan.jumlah, hitungan.baris[:BARIS_PENANDA_MAKS])
            for kata, hitungan in ukuran.penanda.items()
            if hitungan.jumlah and kata not in dipakai]


def batas_lebar(kunci: str, rentang: Rentang) -> tuple[float, float]:
    lebar = (rentang.maksimum - rentang.minimum) * PELEBARAN
    if kunci in KUNCI_LAJU:
        lebar = max(lebar, PELEBARAN_LAJU_MINIMUM)
    return rentang.minimum - lebar, rentang.maksimum + lebar


def di_luar(arah: str, nilai: float, batas: tuple[float, float]) -> bool:
    bawah, atas = batas
    keluar = {BAWAH: nilai < bawah, ATAS: nilai > atas, LUAR: nilai < bawah or nilai > atas}
    return keluar[arah]
