"""p_value_inconsistent: a p value printed next to a claim of significance ("p < 0.05",
"p = 0.03") is replaced by "p = 0.21" while the "significant" wording stays.
"""

import re

from .peta_naskah import situs
from .tanaman import ganti_rentang, pilih_situs

NILAI_P = re.compile(r"\bp\s*(?:<|=|≤)\s*0?\.0\d*\b")
KATA_SIGNIFIKAN = re.compile(r"\bsignificant(?:ly)?\b", re.IGNORECASE)
P_BARU = "p = 0.21"


def tanam(peta, rng):
    baris_signifikan = [no for no in situs(peta, "result", "discussion", "abstract")
                        if KATA_SIGNIFIKAN.search(peta.baris[no - 1])]
    calon = [(no, *ganti_rentang(peta.baris[no - 1], cocok, P_BARU)) for no in baris_signifikan
             for cocok in NILAI_P.finditer(peta.baris[no - 1])]
    return pilih_situs(peta, calon, rng)
