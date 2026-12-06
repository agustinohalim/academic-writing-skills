"""overclaim: in the Abstract, Discussion or Conclusion a hedge from claim_strength.RAGU is replaced
by its strong form ("may improve" -> "improves", "suggest" -> "demonstrate", "could" -> "will"), so
the claim outgrows its evidence. Hedges without a strong form in BENTUK_KUAT are not used; "may" is
used only before a verb (not before "not", "also" and similar words, which would leave a broken
sentence).
"""

import re

from claim_strength import RAGU

from .peta_naskah import situs
from .tanaman import ganti_kata, ganti_rentang, pilih_situs

BENTUK_KUAT = {"suggest": "demonstrate", "suggests": "demonstrates", "suggested": "demonstrated",
               "indicate": "prove", "indicates": "proves", "indicated": "proved",
               "could": "will", "might": "will", "likely": "certainly", "possibly": "certainly"}
MAY_KATA_KERJA = re.compile(r"\bmay\s+(?!(?:not|also|well|even|still|only|partly)\b)([a-z]+)\b")
KERJA_TAK_BERATURAN = {"be": "is", "have": "has"}


def tanam(peta, rng):
    calon = [(no, *rentang) for no in situs(peta, "abstract", "discussion", "conclusion")
             for rentang in penguatan(peta.baris[no - 1])]
    return pilih_situs(peta, calon, rng)


def penguatan(teks):
    pilihan = [ganti_kata(teks, ragu, BENTUK_KUAT[ragu]) for ragu in RAGU if ragu in BENTUK_KUAT]
    return [rentang for rentang in pilihan + [kuatkan_may(teks)] if rentang]


def kuatkan_may(teks):
    cocok = MAY_KATA_KERJA.search(teks)
    if not cocok:
        return None
    return ganti_rentang(teks, cocok, orang_ketiga(cocok.group(1)))


def orang_ketiga(kerja):
    if kerja in KERJA_TAK_BERATURAN:
        return KERJA_TAK_BERATURAN[kerja]
    if re.search(r"(?:s|x|z|ch|sh|o)$", kerja):
        return kerja + "es"
    if re.search(r"[^aeiou]y$", kerja):
        return kerja[:-1] + "ies"
    return kerja + "s"
