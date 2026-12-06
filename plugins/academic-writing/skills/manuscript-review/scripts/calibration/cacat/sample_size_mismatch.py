"""sample_size_mismatch: a sample size stated in the Methods ("n = 120", "N = 120", "120 patients")
and repeated later in the Results is raised by 7-15 % (rounded) in the Results copy, so the two
disagree.
"""

import re

from .peta_naskah import situs
from .tanaman import ganti_di, ganti_rentang

UKURAN_SAMPEL = re.compile(r"\b[nN]\s*=\s*(\d+)\b|\b(\d+)\s+(?:patients|participants|records|"
                           r"recordings|subjects)\b")


def tanam(peta, rng):
    di_metode = {ukuran(cocok) for no in situs(peta, "method")
                 for cocok in UKURAN_SAMPEL.finditer(peta.baris[no - 1])}
    calon = [(no, cocok) for no in situs(peta, "result")
             for cocok in UKURAN_SAMPEL.finditer(peta.baris[no - 1]) if ukuran(cocok) in di_metode]
    if not calon:
        return None
    no, cocok = rng.choice(calon)
    n = ukuran(cocok)
    pengganti = cocok.group(0).replace(str(n), str(ubah_ukuran(n, rng)), 1)
    return ganti_di(peta, no, *ganti_rentang(peta.baris[no - 1], cocok, pengganti))


def ukuran(cocok):
    return int(cocok.group(1) or cocok.group(2))


def ubah_ukuran(n, rng):
    return max(n + 1, round(n * (1 + rng.uniform(0.07, 0.15))))
