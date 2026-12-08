"""Check that a rewrite of a manuscript changed only its presentation, before it is used as a
stability control (compare_panels.py --kind rewrite).

Both files are read on the body before the reference list. Heavy checks: the multiset of printed
numbers (with the percent flag), the multiset of citations, the reference entries, the table rows,
the heading sequence, and the total counts of hedges and of boosters (claim_strength.py's lexicons)
must be the same in both. Light findings, which do not change the exit status: a body word count
that moved by more than 15%, and a rewrite in which fewer than 30% of the sentences are new (the
wording barely moved, so the control is weak). A manuscript without a reference list is fine: the
references check then compares two empty lists.

The Markdown report has a PASS or FAIL title, one row per check, and one section per failing check
listing what differs. Without --out it is printed. --json writes
{"pass", "checks": [{"check", "passed", "details"}], "light"}.

Usage:
    python check_rewrite.py original.md rewrite.md
    python check_rewrite.py original.md rewrite.md --out rewrite_check.md --json rewrite_check.json

Exit status: 0 presentation-only (light findings allowed); 1 any heavy finding; 2 usage error (one
line on stderr): a missing or unreadable manuscript, or an output that cannot be written.
"""

import os
import sys
from typing import NamedTuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from calibration import (GalatKalibrasi, baca_naskah, json_tulisan, laporan_tulisan,  # noqa: E402
                         periksa_tulisan, tulis_keluaran)

OPSI = ("--out", "--json")


class Argumen(NamedTuple):
    asli: str
    ulang: str
    out: str | None
    out_json: str | None


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    argumen = baca_argumen(argv)
    if argumen is None:
        print(__doc__)
        return 2
    try:
        hasil = jalankan(argumen)
    except GalatKalibrasi as e:
        print(f"check_rewrite: {e}", file=sys.stderr)
        return 2
    if argumen.out:
        print(f"presentation-only rewrite check: {'PASS' if hasil.lolos else 'FAIL'}; "
              f"report: {argumen.out}")
    return 0 if hasil.lolos else 1


def jalankan(argumen):
    """Checks the rewrite and writes the outputs; returns HasilTulisan, raises GalatKalibrasi."""
    hasil = periksa_tulisan(baca_naskah(argumen.asli), baca_naskah(argumen.ulang))
    tulis_keluaran(laporan_tulisan(hasil), argumen.out, json_tulisan(hasil), argumen.out_json)
    return hasil


def baca_argumen(argv):
    """Returns Argumen, or None on a usage error."""
    opsi, posisi = {}, []
    sisa = iter(argv)
    for kata in sisa:
        if kata in OPSI:
            opsi[kata] = next(sisa, "")
        else:
            posisi.append(kata)
    if len(posisi) != 2 or "" in opsi.values():
        return None
    return Argumen(posisi[0], posisi[1], opsi.get("--out"), opsi.get("--json"))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
