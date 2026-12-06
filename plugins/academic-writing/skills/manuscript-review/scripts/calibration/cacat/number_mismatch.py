"""number_mismatch: a decimal number printed in the Abstract and again in the body gets a different
value in the Abstract: 3 to 8 added to or subtracted from its last printed digit, the number of
decimals kept (0.81 -> 0.86). The body copy is read from every body line outside the Abstract,
planted or not, so an earlier defect on that line does not hide the number.
"""

import re

from manuscript_body import body_lines

from .peta_naskah import situs
from .tanaman import ganti_di, ganti_rentang

ANGKA_DESIMAL = re.compile(r"(?<![\d.])\d+\.\d+(?![\d.])")


def tanam(peta, rng):
    di_badan = angka_badan(peta)
    calon = [(no, cocok) for no in situs(peta, "abstract")
             for cocok in ANGKA_DESIMAL.finditer(peta.baris[no - 1]) if cocok.group(0) in di_badan]
    if not calon:
        return None
    no, cocok = rng.choice(calon)
    rentang = ganti_rentang(peta.baris[no - 1], cocok, ubah_angka(cocok.group(0), rng))
    return ganti_di(peta, no, *rentang)


def angka_badan(peta):
    return {angka for badan in body_lines(peta.baris) if not badan.in_abstract
            for angka in ANGKA_DESIMAL.findall(badan.text)}


def ubah_angka(teks, rng):
    desimal = len(teks.split(".")[1])
    nilai = int(teks.replace(".", ""))
    langkah = rng.randint(3, 8) * rng.choice((1, -1))
    if nilai + langkah < 0:
        langkah = -langkah
    digit = str(nilai + langkah).rjust(desimal + 1, "0")
    return f"{digit[:-desimal]}.{digit[-desimal:]}"
