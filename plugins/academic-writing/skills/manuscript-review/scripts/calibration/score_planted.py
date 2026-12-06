"""Count how many planted defects a consolidated review caught.

Reads key.json written by plant_defects.py and the findings_final.json of a workspace the panel
reviewed the planted copy in (run consolidate_review.py on it first). A defect is detected by a
verified issue cluster whose line is within --window lines of the planted line (default 2), or
whose normalised quote shares with the planted text a run of whole words at least 20 characters
long that holds a word the planting changed (any word of an inserted sentence). Each defect counts
once, with the roles that caught it and the highest severity.

The Markdown report gives the detection rate k/K, a table per defect, detection per type and per
role, and the defects seen only at minor severity ("seen but under-rated"). Without --out it is
printed.

Usage:
    python score_planted.py calibration/run1/key.json review/2026-12-06-planted
    python score_planted.py key.json review/planted --out score.md --window 3

Exit status: 0 report written (a measurement, whatever the rate); 2 usage error (one line on
stderr): a key.json that cannot be read or lacks a field (source, seed, defects with id, type,
section, line, before, after), a workspace without a readable findings_final.json, a bad --window,
or a report that cannot be written.
"""

import os
import sys
from typing import NamedTuple

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "..", "scientific-article-writing", "scripts"))
from calibration import (GalatKalibrasi, KeluaranGagal, baca_kunci, laporan_skor,  # noqa: E402
                         nilai, terdeteksi)
from diff_review import BelumDikonsolidasi, muat  # noqa: E402
from markdown_output import write_markdown  # noqa: E402


class Argumen(NamedTuple):
    kunci: str
    ruang: str
    out: str | None
    jendela: int


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    argumen = baca_argumen(argv)
    if argumen is None:
        print(__doc__)
        return 2
    try:
        deteksi = jalankan(argumen)
    except (GalatKalibrasi, BelumDikonsolidasi) as e:
        print(f"score_planted: {e}", file=sys.stderr)
        return 2
    if argumen.out:
        print(f"{terdeteksi(deteksi)}/{len(deteksi)} planted defects detected; "
              f"report: {argumen.out}")
    return 0


def jalankan(argumen):
    """Scores and writes the report; raises GalatKalibrasi or BelumDikonsolidasi when it cannot."""
    kunci, final = baca_kunci(argumen.kunci), muat(argumen.ruang)
    deteksi = nilai(kunci, final, argumen.jendela)
    try:
        write_markdown(argumen.out, "\n".join(laporan_skor(kunci, deteksi)) + "\n")
    except OSError as e:
        raise KeluaranGagal(e) from e
    return deteksi


def baca_argumen(argv):
    """Returns Argumen, or None on a usage error."""
    opsi, posisi = {"--window": "2"}, []
    sisa = iter(argv)
    for kata in sisa:
        if kata in ("--out", "--window"):
            opsi[kata] = next(sisa, "")
        else:
            posisi.append(kata)
    if len(posisi) != 2 or opsi.get("--out") == "" or not opsi["--window"].isdigit():
        return None
    return Argumen(posisi[0], posisi[1], opsi.get("--out"), int(opsi["--window"]))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
