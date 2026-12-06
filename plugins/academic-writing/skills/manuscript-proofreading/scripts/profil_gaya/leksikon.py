"""Word lists per language (en, id) for the measures, and language detection from function
words. English hedges and boosters are manuscript-review's claim_strength lexicons; Indonesian
marker words are the kata-inflasi and inggris-tak-perlu rules of pola/claudish_id.json."""

import re
from collections import Counter
from typing import NamedTuple

from claim_strength import PENGUAT, RAGU
from periksa_gaya import POLA_BAKU, muat_pola

from .teks import daftar_kata

ATURAN_PENANDA_ID = ("kata-inflasi", "inggris-tak-perlu")
PENANDA_EN = ("delve", "intricate", "pivotal", "crucial", "landscape", "tapestry", "underscore",
              "showcase", "leverage", "robust", "seamless", "notably", "comprehensive",
              "multifaceted", "realm", "foster")


class Leksikon(NamedTuple):
    kata_fungsi: tuple[str, ...]
    ragu: tuple[str, ...]
    penguat: tuple[str, ...]
    transisi: tuple[str, ...]
    verba_lapor: tuple[str, ...]
    orang_pertama: tuple[str, ...]
    penanda: dict[str, re.Pattern[str]]
    pasif: re.Pattern[str]


def penanda_inggris() -> dict[str, re.Pattern[str]]:
    return {kata: re.compile(rf"\b{kata.removesuffix('e')}\w*", re.IGNORECASE)
            for kata in PENANDA_EN}


def penanda_indonesia() -> dict[str, re.Pattern[str]]:
    aturan_penanda = [aturan for aturan in muat_pola(POLA_BAKU)["leksikal"]
                      if aturan["id"] in ATURAN_PENANDA_ID]
    return {pola.replace(r"\b", ""): terkompilasi for aturan in aturan_penanda
            for pola, terkompilasi in zip(aturan["pola"], aturan["terkompilasi"])}


INGGRIS = Leksikon(
    kata_fungsi=("the", "of", "and", "to", "in", "is", "that"),
    ragu=RAGU,
    penguat=PENGUAT,
    transisi=("However,", "Moreover,", "Furthermore,", "Additionally,", "In addition,", "Notably,",
              "Importantly,"),
    verba_lapor=("show", "suggest", "indicate", "demonstrate", "report", "find", "observe",
                 "propose", "argue", "note"),
    orang_pertama=("we", "our", "us", "I", "my"),
    penanda=penanda_inggris(),
    pasif=re.compile(r"\b(?:am|is|are|was|were|be|been|being)\s+(?:\w+\s+)?\w{2,}(?:ed|en)\b",
                     re.IGNORECASE),
)

INDONESIA = Leksikon(
    kata_fungsi=("yang", "dan", "di", "untuk", "dengan", "pada", "ini", "dari"),
    ragu=("mungkin", "cenderung", "tampaknya", "diduga", "kemungkinan", "barangkali", "agaknya"),
    penguat=("membuktikan", "terbukti", "jelas", "pasti", "selalu", "sangat", "tidak diragukan"),
    transisi=("Namun,", "Selain itu,", "Lebih lanjut,", "Oleh karena itu,", "Dengan demikian,",
              "Perlu dicatat"),
    verba_lapor=("menunjukkan", "mengindikasikan", "melaporkan", "menemukan", "mengamati",
                 "mengusulkan", "menyatakan"),
    orang_pertama=("kami", "saya", "penulis"),
    penanda=penanda_indonesia(),
    pasif=re.compile(r"\bdi[a-z]{3,}(?:kan|i)\b", re.IGNORECASE),
)

LEKSIKON = {"en": INGGRIS, "id": INDONESIA}


def deteksi_bahasa(teks: str) -> str:
    kemunculan = Counter(kata.lower() for kata in daftar_kata(teks))
    return max(LEKSIKON, key=lambda bahasa: sum(kemunculan[kata]
                                                for kata in LEKSIKON[bahasa].kata_fungsi))
