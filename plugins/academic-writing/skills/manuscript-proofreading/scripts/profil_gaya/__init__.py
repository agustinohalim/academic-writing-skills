"""Style profile behind style_profile.py: sample loading and cleaning, the measures, the profile
file, the comparison with the author's range, and the Markdown report."""

import os
import sys

_SKILLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, os.path.join(_SKILLS, "research-integrity", "scripts"))
sys.path.insert(0, os.path.join(_SKILLS, "manuscript-review", "scripts"))

from .banding import bandingkan, penanda_baru  # noqa: E402
from .errors import BerkasTakTerpakai  # noqa: E402
from .laporan import laporan  # noqa: E402
from .leksikon import deteksi_bahasa  # noqa: E402
from .profil import bangun_profil, muat_profil, peringatan_tipis, simpan_profil  # noqa: E402
from .teks import Prosa, prosa_berkas, tulis_teks  # noqa: E402
from .ukuran import ukur  # noqa: E402

__all__ = ["BerkasTakTerpakai", "Prosa", "bandingkan", "bangun_profil", "deteksi_bahasa",
           "laporan", "muat_profil", "penanda_baru", "peringatan_tipis", "prosa_berkas",
           "simpan_profil", "tulis_teks", "ukur"]
