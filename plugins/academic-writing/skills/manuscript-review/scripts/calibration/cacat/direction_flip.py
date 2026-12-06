"""direction_flip: in Results or Discussion one comparative word is swapped for its opposite (whole
word, case kept), so the sentence reports the reverse of the finding.
"""

from .peta_naskah import situs
from .tanaman import ganti_kata, pilih_situs

LAWAN = (("higher", "lower"), ("increased", "decreased"), ("outperformed", "underperformed"),
         ("better", "worse"), ("more", "fewer"))
ARAH = LAWAN + tuple((kanan, kiri) for kiri, kanan in LAWAN)


def tanam(peta, rng):
    calon = [(no, *rentang) for no in situs(peta, "result", "discussion") for kata, lawan in ARAH
             if (rentang := ganti_kata(peta.baris[no - 1], kata, lawan))]
    return pilih_situs(peta, calon, rng)
