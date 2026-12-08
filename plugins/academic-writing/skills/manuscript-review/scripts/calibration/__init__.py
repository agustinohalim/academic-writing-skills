"""Panel calibration behind plant_defects.py and score_planted.py: plant known defects in a copy of
a finished manuscript, let the normal five-role panel review that copy without seeing the key, then
count how many defects the consolidated review caught. Its stability controls sit behind
check_rewrite.py (is a rewrite presentation-only?) and compare_panels.py (did the verdict hold
still across a repeat or a rewrite?).

Needs the manuscript-review scripts folder on sys.path (every CLI inserts it); this package adds
research-integrity's scripts folder for manuscript_body and scientific-article-writing's for
markdown_output.
"""

import os
import sys

SKILLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, os.path.join(SKILLS, "research-integrity", "scripts"))
sys.path.insert(0, os.path.join(SKILLS, "scientific-article-writing", "scripts"))
from .cacat import KATALOG  # noqa: E402
from .galat import (FinalTakLengkap, GalatKalibrasi, KeluaranGagal, KunciRusak,  # noqa: E402
                    MetaTakTerbaca, NaskahTakTerbaca, PasanganTakSebanding, TakTertanam)
from .keluaran import tulis_keluaran  # noqa: E402
from .kunci import BERKAS_KUNCI, baca_kunci, folder_terlarang, susun_kunci, tulis_kunci  # noqa: E402
from .kutipan import kutipan_bertemu  # noqa: E402
from .laporan_skor import laporan_skor  # noqa: E402
from .naskah import baca_naskah  # noqa: E402
from .penanaman import HasilTanam, tanam_cacat  # noqa: E402
from .penilaian import Deteksi, mengenai, nilai, terdeteksi  # noqa: E402
from .stabilitas import (JENIS, Stabilitas, Tinjauan, bandingkan, json_stabilitas,  # noqa: E402
                         laporan_stabilitas, masalah_pasangan, muat_tinjauan)
from .tulisan_ulang import (HasilTulisan, json_tulisan, laporan_tulisan,  # noqa: E402
                            periksa_tulisan)

__all__ = ["BERKAS_KUNCI", "JENIS", "KATALOG", "Deteksi", "FinalTakLengkap", "GalatKalibrasi",
           "HasilTanam", "HasilTulisan", "KeluaranGagal", "KunciRusak", "MetaTakTerbaca",
           "NaskahTakTerbaca", "PasanganTakSebanding", "Stabilitas", "TakTertanam", "Tinjauan",
           "baca_kunci", "baca_naskah", "bandingkan", "folder_terlarang", "json_stabilitas", "json_tulisan", "kutipan_bertemu",
           "laporan_skor", "laporan_stabilitas", "laporan_tulisan", "masalah_pasangan", "mengenai",
           "muat_tinjauan", "nilai", "periksa_tulisan", "susun_kunci", "tanam_cacat", "terdeteksi",
           "tulis_keluaran", "tulis_kunci"]
