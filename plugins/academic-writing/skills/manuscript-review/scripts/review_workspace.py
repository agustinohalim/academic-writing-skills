"""Read a review workspace made by prepare_review.py, and the panel's role files in it.

muat_ruang_kerja() reads the frozen manuscript, its sections, and the optional files (machine.json,
meta.json, merges.json written by the orchestrator, journal_fit.md). baca_panel() reads every
findings/<role>.json: each is validated against the schema (references/finding-schema.md), and a
file that is not valid JSON or lacks a required key adds only its schema errors. From the rest come
the dimension scores (median and spread), every finding with its quote verified against the
manuscript and its line and section corrected, the editor's desk verdict, the devil's advocate's
counter-argument, and the questions a role marked not assessable. Every finding also carries
absence_found: the "absent" terms it lists that the manuscript does contain (grounding/ketiadaan.py).

A workspace without manuscript.md, sections.json or findings/ was not prepared by
prepare_review.py: muat_ruang_kerja() raises RuangKerjaTakSiap, a usage error for the caller. An
optional file or a role file that cannot be read becomes a schema error, never a crash.
"""

import json
import os
import statistics
from typing import NamedTuple

from grounding import cek_ketiadaan
from review_schema import DIMENSIONS, SEVERITIES, validasi
from verify_quotes import verifikasi


class RuangKerja(NamedTuple):
    jalur: str
    baris: list
    seksi: list
    mesin: list
    meta: dict
    gabungan: list
    ada_fit: bool


class Panel(NamedTuple):
    temuan: list
    skor: dict
    meja: dict | None
    peran_jalan: set
    tak_nilai: list
    sanggahan: str


class RuangKerjaTakSiap(Exception):
    def __init__(self, jalur, sebab):
        super().__init__(f"{jalur} is not a workspace prepared by prepare_review.py ({sebab})")
        self.jalur = jalur


def muat_ruang_kerja(jalur):
    """Returns (RuangKerja, schema errors of its optional files)."""
    try:
        with open(os.path.join(jalur, "manuscript.md"), encoding="utf-8") as f:
            baris = f.read().splitlines()
        with open(os.path.join(jalur, "sections.json"), encoding="utf-8") as f:
            seksi = json.load(f)
    except (OSError, ValueError) as e:
        raise RuangKerjaTakSiap(jalur, e) from e
    if not os.path.isdir(os.path.join(jalur, "findings")):
        raise RuangKerjaTakSiap(jalur, "no findings/ folder")
    bacaan = {nama: baca_json_opsional(os.path.join(jalur, nama), bawaan)
              for nama, bawaan in (("machine.json", []), ("meta.json", {}), ("merges.json", []))}
    ruang = RuangKerja(jalur=jalur, baris=baris, seksi=seksi, mesin=bacaan["machine.json"][0],
                       meta=bacaan["meta.json"][0], gabungan=bacaan["merges.json"][0],
                       ada_fit=os.path.exists(os.path.join(jalur, "journal_fit.md")))
    return ruang, [g for _, galat in bacaan.values() for g in galat]


def baca_json_opsional(berkas, bawaan):
    """Returns (data, or bawaan when the file is absent or unreadable, and its schema errors)."""
    if not os.path.exists(berkas):
        return bawaan, []
    try:
        with open(berkas, encoding="utf-8") as f:
            return json.load(f), []
    except (OSError, ValueError) as e:
        return bawaan, [f"{os.path.basename(berkas)}: not readable as JSON ({e})"]


def baca_panel(ruang):
    """Returns (Panel, schema errors of the role files)."""
    folder = os.path.join(ruang.jalur, "findings")
    peran_jalan = [nama[:-5] for nama in sorted(os.listdir(folder)) if nama.endswith(".json")]
    bacaan = {role: baca_peran(folder, role) for role in peran_jalan}
    isi = {role: data for role, (data, _) in bacaan.items() if data is not None}
    meja = isi.get("editor", {}).get("desk_decision")
    daftar_sanggahan = [data["strongest_counterargument"] for data in isi.values()
                        if data.get("strongest_counterargument")]
    tak_nilai = [{**n, "role": role} for role, data in isi.items()
                 for n in data.get("not_assessable") or []
                 if isinstance(n, dict) and n.get("question") and n.get("missing")]
    panel = Panel(temuan=[t for role, data in isi.items() for t in temuan_peran(role, data, ruang)],
                  skor=ringkas_skor(isi), meja=meja if isinstance(meja, dict) else None,
                  peran_jalan=set(peran_jalan), tak_nilai=tak_nilai,
                  sanggahan=daftar_sanggahan[-1] if daftar_sanggahan else "")
    return panel, [g for _, galat in bacaan.values() for g in galat]


def baca_peran(folder, role):
    """Returns (role file data, or None when unusable, and its schema errors)."""
    try:
        with open(os.path.join(folder, role + ".json"), encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return None, [f"{role}: invalid JSON ({e})"]
    except (OSError, UnicodeDecodeError) as e:
        return None, [f"{role}: not readable ({e})"]
    galat = validasi(role, data)
    tak_terpakai = any(g.startswith(f"{role}: missing") or "top level" in g for g in galat)
    return (None if tak_terpakai else data), galat


def ringkas_skor(isi):
    mentah = {d: [data["scores"][d] for data in isi.values()
                  if isinstance(data["scores"].get(d), (int, float))] for d in DIMENSIONS}
    return {d: {"median": statistics.median(v), "min": min(v), "max": max(v)}
            for d, v in mentah.items() if v}


def temuan_peran(role, data, ruang):
    return [lengkapi_temuan({**t, "role": role, "id": t.get("id") or f"{role}-{i}"}, ruang)
            for i, t in enumerate(data["findings"], 1)
            if t.get("severity") in SEVERITIES and t.get("dimension") in DIMENSIONS]


def lengkapi_temuan(temuan, ruang):
    terverifikasi, no = verifikasi(temuan, ruang.baris)
    seksi = [s["title"] for s in ruang.seksi if s["start"] <= (no or 0) <= s["end"]]
    return {**temuan, "uid": f"{temuan['role']}:{temuan['id']}", "quote_verified": terverifikasi,
            "line": no, "section": seksi[-1] if seksi else "",
            "absence_found": cek_ketiadaan(temuan, ruang.baris)}
