"""The comparison itself: one Butir per item (decision, readiness, desk verdict, each dimension
median, counted clusters per severity), each marked moved or not, and the verdict.

Counted clusters are those late_findings.terhitung keeps. A median moves when it differs by at least
1 on one of the kind's science dimensions; a cluster count moves only for critical clusters.
"""

from collections import Counter
from typing import NamedTuple

from late_findings import terhitung
from review_schema import DIMENSIONS, SEVERITIES

from .jenis import Jenis

KLASTER_PENENTU = "critical"
GESER_MEDIAN = 1


class Butir(NamedTuple):
    nama: str
    dasar: str
    kontrol: str
    bergeser: bool


class Stabilitas(NamedTuple):
    jenis: Jenis
    putusan: str
    alasan: list
    butir: list
    ruang_dasar: str
    ruang_kontrol: str


def bandingkan(jenis, dasar, kontrol):
    """Stabilitas of `kontrol` against `dasar` (Tinjauan each) under `jenis` (a Jenis)."""
    butir = (butir_putusan(dasar.final, kontrol.final)
             + butir_skor(jenis, dasar.final, kontrol.final)
             + butir_klaster(dasar.final, kontrol.final))
    alasan = alasan_geser(butir)
    return Stabilitas(jenis, "MOVED" if alasan else "STABLE", alasan, butir, dasar.jalur,
                      kontrol.jalur)


def butir_putusan(dasar, kontrol):
    awal, akhir = keputusan_panel(dasar), keputusan_panel(kontrol)
    return [Butir(nama, awal[nama], akhir[nama], awal[nama] != akhir[nama]) for nama in awal]


def keputusan_panel(final):
    return {"decision": final["decision"],
            "readiness": "READY" if final["ready"] else "NOT READY",
            "desk verdict": final["desk_decision"]["verdict"]}


def butir_skor(jenis, dasar, kontrol):
    return [butir_median(jenis, dimensi, dasar, kontrol) for dimensi in DIMENSIONS]


def butir_median(jenis, dimensi, dasar, kontrol):
    awal, akhir = (final["scores"][dimensi]["median"] for final in (dasar, kontrol))
    selisih = akhir - awal
    tampil_akhir = f"{akhir:g} ({selisih:+g})" if selisih else f"{akhir:g}"
    bergeser = dimensi in jenis.dimensi_sains and abs(selisih) >= GESER_MEDIAN
    return Butir(f"{dimensi} median", f"{awal:g}", tampil_akhir, bergeser)


def butir_klaster(dasar, kontrol):
    awal, akhir = hitung_klaster(dasar), hitung_klaster(kontrol)
    return [Butir(f"{keparahan} clusters (counted)", str(awal[keparahan]), str(akhir[keparahan]),
                  keparahan == KLASTER_PENENTU and awal[keparahan] != akhir[keparahan])
            for keparahan in SEVERITIES]


def hitung_klaster(final):
    return Counter(klaster["severity"] for klaster in final["clusters"] if terhitung(klaster))


def alasan_geser(butir):
    return [f"{b.nama}: {b.dasar} -> {b.kontrol}" for b in butir if b.bergeser]
