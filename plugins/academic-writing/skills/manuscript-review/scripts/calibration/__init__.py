"""Panel calibration behind plant_defects.py and score_planted.py: plant known defects in a copy of
a finished manuscript, let the normal five-role panel review that copy without seeing the key, then
count how many defects the consolidated review caught.

Needs the manuscript-review scripts folder on sys.path (both CLIs insert it); this package adds
research-integrity's scripts folder for manuscript_body.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "..", "..", "research-integrity", "scripts"))
from .cacat import KATALOG  # noqa: E402
from .galat import (GalatKalibrasi, KeluaranGagal, KunciRusak, NaskahTakTerbaca,  # noqa: E402
                    TakTertanam)
from .kunci import BERKAS_KUNCI, baca_kunci, folder_terlarang, susun_kunci, tulis_kunci  # noqa: E402
from .kutipan import kutipan_bertemu  # noqa: E402
from .laporan_skor import laporan_skor  # noqa: E402
from .penanaman import HasilTanam, tanam_cacat  # noqa: E402
from .penilaian import Deteksi, mengenai, nilai, terdeteksi  # noqa: E402

__all__ = ["BERKAS_KUNCI", "KATALOG", "Deteksi", "GalatKalibrasi", "HasilTanam", "KeluaranGagal",
           "KunciRusak", "NaskahTakTerbaca", "TakTertanam", "baca_kunci", "folder_terlarang",
           "kutipan_bertemu", "laporan_skor", "mengenai", "nilai", "susun_kunci", "tanam_cacat",
           "terdeteksi", "tulis_kunci"]
