"""Compare two consolidated panel reviews made while the science was held fixed, to see whether the
verdict holds still.

--kind repeat: the same frozen manuscript reviewed by two independent panel runs (two workspaces
prepared from the same file; equal sha256 in meta.json). Any movement is panel noise.
--kind rewrite: the control workspace reviewed a presentation-only rewrite of the baseline's
manuscript (check it first with check_rewrite.py; the sha256 must differ). Movement on a science
dimension means the panel reacted to wording.

Both workspaces must be consolidated by consolidate_review.py and have run the full five-role panel.
Compared: decision, readiness, the editor's desk verdict, every dimension median (with the delta),
and counted clusters per severity (late major and minor clusters are not counted). The verdict is
MOVED when the decision, readiness or desk verdict differs, a median differs by 1 or more on a
science dimension (all seven for repeat; all but presentation for rewrite), or the number of counted
critical clusters differs; otherwise STABLE. Each reason is listed.

Without --out the report is printed; with it, one summary line is printed. --json writes
{"kind", "verdict", "reasons", "items"}.

Usage:
    python compare_panels.py review/run-a review/run-b --kind repeat
    python compare_panels.py review/original review/rewrite --kind rewrite --out stability.md

Exit status: 0 report written (a measurement, whatever the verdict); 2 usage error (one line on
stderr): --kind missing or not repeat or rewrite, a workspace without a readable findings_final.json
or meta.json, a findings_final.json lacking a field the comparison reads, a repeat whose
manuscripts differ or a rewrite whose manuscripts are the same, a workspace that did not run the
full panel, or an output that cannot be written (files this run wrote are then removed).
"""

import os
import sys
from typing import NamedTuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from calibration import (JENIS, GalatKalibrasi, PasanganTakSebanding, bandingkan,  # noqa: E402
                         json_stabilitas, laporan_stabilitas, masalah_pasangan, muat_tinjauan,
                         tulis_keluaran)
from diff_review import BelumDikonsolidasi  # noqa: E402

OPSI = ("--kind", "--out", "--json")


class Argumen(NamedTuple):
    dasar: str
    kontrol: str
    jenis: str | None
    out: str | None
    out_json: str | None


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    argumen = baca_argumen(argv)
    if argumen is None:
        print(__doc__)
        return 2
    if argumen.jenis not in JENIS:
        return tolak(f"--kind must be {' or '.join(JENIS)}")
    try:
        stabilitas = jalankan(argumen)
    except (GalatKalibrasi, BelumDikonsolidasi) as e:
        return tolak(str(e))
    if argumen.out:
        print(f"panel stability ({stabilitas.jenis.nama}): {stabilitas.putusan}; "
              f"report: {argumen.out}")
    return 0


def tolak(masalah):
    print(f"compare_panels: {masalah}", file=sys.stderr)
    return 2


def jalankan(argumen):
    """Returns Stabilitas after writing the outputs; raises GalatKalibrasi or BelumDikonsolidasi."""
    jenis = JENIS[argumen.jenis]
    dasar, kontrol = muat_tinjauan(argumen.dasar), muat_tinjauan(argumen.kontrol)
    masalah = masalah_pasangan(jenis, dasar, kontrol)
    if masalah:
        raise PasanganTakSebanding(masalah)
    stabilitas = bandingkan(jenis, dasar, kontrol)
    tulis_keluaran(laporan_stabilitas(stabilitas), argumen.out, json_stabilitas(stabilitas),
                   argumen.out_json)
    return stabilitas


def baca_argumen(argv):
    """Returns Argumen, or None on a usage error; a missing or unknown --kind is checked in main."""
    opsi, posisi = {}, []
    sisa = iter(argv)
    for kata in sisa:
        if kata in OPSI:
            opsi[kata] = next(sisa, "")
        else:
            posisi.append(kata)
    if len(posisi) != 2 or "" in opsi.values():
        return None
    return Argumen(posisi[0], posisi[1], opsi.get("--kind"), opsi.get("--out"),
                   opsi.get("--json"))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
