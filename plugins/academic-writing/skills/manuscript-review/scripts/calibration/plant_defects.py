"""Plant known defects in a copy of a finished manuscript, to measure whether the review panel
catches them.

Writes <dir>/manuscript.md (the planted copy) and <dir>/key.json (what was planted where: source,
seed, and per defect its id, type, line in the planted copy, section, original span and planted
span). Run the normal panel on the planted copy from a workspace that does not contain key.json,
consolidate it, then score it with score_planted.py. Planting is deterministic for a given seed.
Every defect edits one line in place, so line numbers match the original.

Defect types (default: all, tried in seeded order, each at most once, at most one per line):
number_mismatch, direction_flip, overclaim, leakage, unsupported_generalisation,
sample_size_mismatch, p_value_inconsistent. A type with no suitable site in the manuscript is
listed and skipped. Nothing about where the defects went is printed, so the summary can be read
by whoever runs the panel.

Usage:
    python plant_defects.py manuscript.md --out calibration/run1
    python plant_defects.py manuscript.md --out calibration/run1 --seed 3 --count 4
    python plant_defects.py manuscript.md --out calibration/run1 --types overclaim,leakage

Exit status: 0 at least one defect planted; 2 usage error (one line on stderr): unreadable
manuscript, unknown type, --count below 1, <dir> already holding key.json or lying inside a review
workspace, outputs that cannot be written, or no defect could be planted.
"""

import os
import random
import sys
from typing import NamedTuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from calibration import (BERKAS_KUNCI, KATALOG, GalatKalibrasi, KeluaranGagal,  # noqa: E402
                         NaskahTakTerbaca, TakTertanam, folder_terlarang, susun_kunci,
                         tanam_cacat, tulis_kunci)

BAWAAN = {"--out": "", "--seed": "1", "--count": "5", "--types": ",".join(KATALOG)}


class Argumen(NamedTuple):
    naskah: str
    out: str
    seed: int
    jumlah: int
    jenis: list


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    argumen = baca_argumen(argv)
    if argumen is None:
        print(__doc__)
        return 2
    masalah = masalah_argumen(argumen)
    if masalah:
        print(f"plant_defects: {masalah}", file=sys.stderr)
        return 2
    try:
        hasil = jalankan(argumen)
    except GalatKalibrasi as e:
        print(f"plant_defects: {e}", file=sys.stderr)
        return 2
    print(ringkasan(argumen.out, hasil))
    return 0


def baca_argumen(argv):
    """Returns Argumen, or None on a usage error."""
    opsi, posisi = dict(BAWAAN), []
    sisa = iter(argv)
    for kata in sisa:
        if kata in opsi:
            opsi[kata] = next(sisa, "")
        else:
            posisi.append(kata)
    angka_sah = opsi["--seed"].isdigit() and opsi["--count"].isdigit()
    if len(posisi) != 1 or not all(opsi.values()) or not angka_sah:
        return None
    return Argumen(posisi[0], opsi["--out"], int(opsi["--seed"]), int(opsi["--count"]),
                   list(dict.fromkeys(jenis for jenis in opsi["--types"].split(",") if jenis)))


def masalah_argumen(argumen):
    """Why the run cannot start, or None."""
    tak_dikenal = [jenis for jenis in argumen.jenis if jenis not in KATALOG]
    if tak_dikenal:
        return f"unknown defect type(s): {', '.join(tak_dikenal)} (known: {', '.join(KATALOG)})"
    if not argumen.jenis or argumen.jumlah < 1:
        return "--count must be at least 1 and --types must name at least one type"
    return folder_terlarang(argumen.out)


def jalankan(argumen):
    """Plants and writes the planted copy and key; raises GalatKalibrasi when the run cannot."""
    baris = baca_naskah(argumen.naskah)
    hasil = tanam_cacat(baris, argumen.jenis, argumen.jumlah, random.Random(argumen.seed))
    if not hasil.tanaman:
        raise TakTertanam(hasil.tanpa_situs)
    tulis_keluaran(argumen, hasil)
    return hasil


def baca_naskah(jalur):
    try:
        with open(jalur, encoding="utf-8") as f:
            return f.read().splitlines()
    except (OSError, UnicodeDecodeError) as e:
        raise NaskahTakTerbaca(jalur, e) from e


def tulis_keluaran(argumen, hasil):
    try:
        os.makedirs(argumen.out, exist_ok=True)
        tulis_naskah(argumen.out, hasil.baris)
        tulis_kunci(argumen.out, susun_kunci(argumen.naskah, argumen.seed, hasil))
    except OSError as e:
        raise KeluaranGagal(e) from e


def tulis_naskah(folder, baris):
    with open(os.path.join(folder, "manuscript.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(baris) + "\n")


def ringkasan(folder, hasil):
    naskah = os.path.join(folder, "manuscript.md")
    kunci = os.path.join(folder, BERKAS_KUNCI)
    teks = [f"planted {len(hasil.tanaman)} defect(s): {naskah}, key: {kunci}"]
    if hasil.tanpa_situs:
        teks.append(f"no site for: {', '.join(hasil.tanpa_situs)}")
    teks.append(f"Run the panel on {naskah} from a workspace that does not contain {BERKAS_KUNCI}.")
    return "\n".join(teks)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
