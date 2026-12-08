"""The wording of the two versions. Heavy: the total count of hedges (RAGU) and of boosters
(PENGUAT) must not change, counted with claim_strength.py's own matcher over the whole body, so a
rewrite that merges or splits sentences keeps its count. Light: a body word count that moved by more
than AMBANG_PANJANG, and a rewrite in which fewer than AMBANG_BARU of the sentences are new.
"""

from collections import Counter

from claim_strength import PENGUAT, RAGU, hitung_istilah
from verify_quotes import normal

from .selisih import Cek

AMBANG_PANJANG = 0.15
AMBANG_BARU = 0.30
LEKSIKON = {"hedges": RAGU, "boosters": PENGUAT}


def cek_kekuatan(asli, ulang):
    selisih = [selisih_leksikon(nama, hitungan_istilah(asli, leksikon),
                                hitungan_istilah(ulang, leksikon))
               for nama, leksikon in LEKSIKON.items()]
    rincian = [baris for baris in selisih if baris]
    return Cek("claim strength", not rincian, rincian)


def hitungan_istilah(versi, leksikon):
    return Counter(hitung_istilah(" ".join(k.text for k in versi.kalimat), leksikon))


def selisih_leksikon(nama, hitungan_asli, hitungan_ulang):
    """'hedges 3 -> 2 (may 1 -> 0)' when the totals differ, or None."""
    if hitungan_asli.total() == hitungan_ulang.total():
        return None
    berubah = [f"{t} {hitungan_asli[t]} -> {hitungan_ulang[t]}"
               for t in sorted(set(hitungan_asli) | set(hitungan_ulang))
               if hitungan_asli[t] != hitungan_ulang[t]]
    return (f"{nama} {hitungan_asli.total()} -> {hitungan_ulang.total()} "
            f"({', '.join(berubah)})")


def catatan_panjang(asli, ulang):
    """The light finding on body length, or None."""
    kata_asli, kata_ulang = jumlah_kata(asli), jumlah_kata(ulang)
    if not kata_asli:
        return None
    perubahan = (kata_ulang - kata_asli) / kata_asli
    if abs(perubahan) <= AMBANG_PANJANG:
        return None
    return (f"length: the rewrite's body has {kata_ulang} words against {kata_asli} in the "
            f"original ({perubahan:+.0%}), more than the {AMBANG_PANJANG:.0%} a "
            "presentation-only rewrite should move")


def jumlah_kata(versi):
    return sum(len(k.text.split()) for k in versi.kalimat)


def catatan_terlalu_mirip(asli, ulang):
    """The light finding on a rewrite whose sentences are too close to the original's, or None."""
    kalimat_ulang = kalimat_normal(ulang)
    if not kalimat_ulang:
        return None
    kalimat_asli = set(kalimat_normal(asli))
    bagian_baru = sum(k not in kalimat_asli for k in kalimat_ulang) / len(kalimat_ulang)
    if bagian_baru >= AMBANG_BARU:
        return None
    return (f"too close: only {bagian_baru:.0%} of the rewrite's {len(kalimat_ulang)} body "
            f"sentences are new (below {AMBANG_BARU:.0%}); the wording barely changed, so the "
            "control is weak")


def kalimat_normal(versi):
    return [normal(k.text).lower() for k in versi.kalimat]
