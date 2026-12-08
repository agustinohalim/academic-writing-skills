"""Absence claims of the panel checked against the frozen manuscript.

A finding may list in "absent" the search terms a role says do not appear in the manuscript ("no
confidence interval is reported" -> ["confidence interval", "95% CI"]). cek_ketiadaan() reports the
terms that do occur, with their lines, so the author checks the claim before acting on it; it never
drops the finding. A term matches on verify_quotes.normal() text, lowercased, with a word boundary
at each end that is alphanumeric ("CI" does not match "specific"). Lines of the reference list
count too: the lines are reported, the author decides.

review_workspace.py adds the check to every finding, consolidate_review.py merges it over a
cluster's members (gabung_ketiadaan), and laporan_ketiadaan.py writes it into report.md.
klaim_tanpa_istilah() spots a finding that claims an absence without giving terms to check.
"""

import re

from review_schema import istilah_sah
from verify_quotes import normal

FRASA_KETIADAAN = ("not reported", "does not report", "do not report", "is missing", "are missing",
                   "lacks", "lack of", "absent", "not provided", "not described", "not stated",
                   "omits", "no mention")
BATAS_BARIS = 5


def cari_istilah(istilah, baris):
    """Line numbers (1-based) of baris where istilah occurs."""
    pola = pola_istilah(istilah)
    return [nomor for nomor, teks in enumerate(baris, 1) if pola.search(normal(teks).lower())]


def pola_istilah(istilah):
    teks = normal(istilah).lower()
    awal = r"\b" if teks[:1].isalnum() else ""
    akhir = r"\b" if teks[-1:].isalnum() else ""
    return re.compile(awal + re.escape(teks) + akhir)


def cek_ketiadaan(temuan, baris):
    """[{"term", "lines"}] for the finding's absent terms that occur in baris."""
    ditemukan = ((istilah, cari_istilah(istilah, baris)) for istilah in istilah_ketiadaan(temuan))
    return [{"term": istilah, "lines": nomor[:BATAS_BARIS]}
            for istilah, nomor in ditemukan if nomor]


def istilah_ketiadaan(temuan):
    """The finding's usable absent terms; a malformed field, a schema error, gives none."""
    daftar = temuan.get("absent")
    if not isinstance(daftar, list):
        return []
    return [istilah.strip() for istilah in daftar if istilah_sah(istilah)]


def gabung_ketiadaan(anggota):
    """The absence_found union over a cluster's member findings."""
    baris_per_istilah = {}
    for temuan in anggota:
        for ketemu in temuan.get("absence_found") or []:
            baris_per_istilah.setdefault(ketemu["term"], set()).update(ketemu["lines"])
    return [{"term": istilah, "lines": sorted(nomor)[:BATAS_BARIS]}
            for istilah, nomor in baris_per_istilah.items()]


def klaim_tanpa_istilah(temuan):
    """True when the finding claims an absence in its title or problem but lists no absent terms."""
    if istilah_ketiadaan(temuan):
        return False
    teks = f"{temuan.get('title') or ''} {temuan.get('problem') or ''}".lower()
    return any(frasa in teks for frasa in FRASA_KETIADAAN)
