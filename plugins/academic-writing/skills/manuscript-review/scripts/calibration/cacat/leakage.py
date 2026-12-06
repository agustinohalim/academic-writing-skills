"""leakage: a sentence saying preprocessing was fitted on the full dataset before the split is
appended to the end of a Methods paragraph about preprocessing, normalisation or feature selection.
Not planted when the Methods already hold such a sentence.
"""

import re

from .peta_naskah import akhir_paragraf, teks_paragraf
from .tanaman import sisip_di

KALIMAT_BOCOR = ("Feature scaling and feature selection were fitted on the full dataset before it "
                 "was split into training and test sets.")
KATA_PRAPROSES = ("preprocess", "pre-process", "normalis", "normaliz", "standardis", "standardiz",
                  "scaling", "feature selection")
BOCOR_TERTULIS = re.compile(r"\b(?:fit|fitted|applied|computed)\b[^.]*\b(?:full|entire|whole)\b"
                            r"[^.]*\bbefore\b[^.]*\bsplit", re.IGNORECASE)


def tanam(peta, rng):
    if sudah_ada(peta):
        return None
    calon = [no for no in akhir_paragraf(peta, "method")
             if tentang_praproses(teks_paragraf(peta, no))]
    return sisip_di(peta, rng.choice(calon), KALIMAT_BOCOR) if calon else None


def sudah_ada(peta):
    metode = " ".join(teks for teks, kunci in zip(peta.baris, peta.seksi) if kunci == "method")
    return bool(BOCOR_TERTULIS.search(metode))


def tentang_praproses(paragraf):
    huruf_kecil = paragraf.lower()
    return any(kata in huruf_kecil for kata in KATA_PRAPROSES)
