"""Grounding the panel's statements in evidence the panel cannot see for itself: absence claims
checked against the frozen manuscript (ketiadaan, laporan_ketiadaan; wired into the consolidation
by review_workspace.py, consolidate_review.py and review_report.py), and suggested literature
checked against OpenAlex (saran_pustaka, laporan_pustaka, behind check_literature_leads.py,
which stops on the errors of galat).

Needs the manuscript-review scripts folder on sys.path (the consolidation scripts and the CLI
have it); this package adds research-integrity's scripts folder for verify_references.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "..", "..", "research-integrity", "scripts"))
from .galat import GalatPustaka, KeluaranGagal, PemakaianSalah  # noqa: E402
from .ketiadaan import (FRASA_KETIADAAN, cari_istilah, cek_ketiadaan,  # noqa: E402
                        gabung_ketiadaan, klaim_tanpa_istilah)
from .laporan_ketiadaan import bagian_ketiadaan, baris_cek  # noqa: E402
from .laporan_pustaka import data_json, jumlah_ditemukan, laporan_md  # noqa: E402
from .saran_pustaka import HasilSaran, Saran, kumpulkan_saran  # noqa: E402

__all__ = ["FRASA_KETIADAAN", "GalatPustaka", "HasilSaran", "KeluaranGagal", "PemakaianSalah",
           "Saran", "bagian_ketiadaan", "baris_cek", "cari_istilah", "cek_ketiadaan", "data_json",
           "gabung_ketiadaan", "jumlah_ditemukan", "klaim_tanpa_istilah", "kumpulkan_saran",
           "laporan_md"]
