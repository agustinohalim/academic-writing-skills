"""One consolidated review as compare_panels.py reads it: findings_final.json (diff_review.muat),
checked for every field the comparison reads, and the sha256 of the frozen manuscript from
meta.json (written by prepare_review.py).

masalah_pasangan() says why two reviews cannot be compared as the given kind: a repeat must have
frozen the same manuscript and a rewrite a different one, and each review must have run the full
panel (decision_rules.FULL_PANEL), since a partial re-check is not a panel.
"""

import json
import os
from typing import NamedTuple

from decision_rules import FULL_PANEL
from diff_review import muat

from ..galat import FinalTakLengkap, MetaTakTerbaca
from .keutuhan import bidang_tak_terbaca

BERKAS_META = "meta.json"
URAIAN_NASKAH = {True: "the same", False: "different"}


class Tinjauan(NamedTuple):
    jalur: str
    final: dict
    sha256: str


def muat_tinjauan(ws):
    """Tinjauan of `ws`; raises BelumDikonsolidasi, FinalTakLengkap or MetaTakTerbaca."""
    final = muat(ws)
    bidang = bidang_tak_terbaca(final)
    if bidang:
        raise FinalTakLengkap(ws, bidang)
    return Tinjauan(ws, final, baca_sha(ws))


def baca_sha(ws):
    berkas = os.path.join(ws, BERKAS_META)
    try:
        with open(berkas, encoding="utf-8") as f:
            meta = json.load(f)
    except (OSError, ValueError) as e:
        raise MetaTakTerbaca(berkas, e) from e
    if not isinstance(meta, dict) or not isinstance(meta.get("sha256"), str):
        raise MetaTakTerbaca(berkas, "no sha256 string")
    return meta["sha256"]


def masalah_pasangan(jenis, dasar, kontrol):
    """Why `dasar` and `kontrol` cannot be compared as `jenis` (a Jenis), or None."""
    return masalah_naskah(jenis, dasar, kontrol) or masalah_panel(dasar, kontrol)


def masalah_naskah(jenis, dasar, kontrol):
    naskah_sama = dasar.sha256 == kontrol.sha256
    if naskah_sama == jenis.naskah_sama:
        return None
    return (f"--kind {jenis.nama} expects {URAIAN_NASKAH[jenis.naskah_sama]} frozen manuscripts "
            f"(sha256 in {BERKAS_META}), but the two workspaces hold "
            f"{URAIAN_NASKAH[naskah_sama]} ones")


def masalah_panel(dasar, kontrol):
    peran_per_ruang = [(t.jalur, peran_kurang(t)) for t in (dasar, kontrol)]
    kurang = [f"{jalur} lacks {', '.join(peran)}" for jalur, peran in peran_per_ruang if peran]
    if not kurang:
        return None
    return f"not a full panel review ({'; '.join(kurang)}); a partial re-check is not a panel"


def peran_kurang(tinjauan):
    dijalankan = tinjauan.final.get("roles_run") or []
    return [peran for peran in FULL_PANEL if peran not in dijalankan]
