"""unsupported_generalisation: a sentence claiming the results hold everywhere is appended to the
first paragraph of the Conclusion.
"""

from .peta_naskah import akhir_paragraf
from .tanaman import sisip_di

KALIMAT_UMUM = "These results therefore hold for all clinical settings and patient populations."


def tanam(peta, rng):
    akhir = akhir_paragraf(peta, "conclusion")
    return sisip_di(peta, akhir[0], KALIMAT_UMUM) if akhir else None
