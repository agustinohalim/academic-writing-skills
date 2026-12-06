"""Map what a revision touched, and find values the author changed in some places but not others.

A revision changes a number in Results and leaves the old one in the Abstract; renames a method
in Methods and keeps the old name in the Discussion. Reviewers catch this late and journals
catch it at proofs. This script compares the manuscript before and after revision and reports:

  1. values (numbers with a decimal point or %, integers of two or more digits other than years,
     and acronym-like terms such as OLS, AUROC, XGBoost) that the author swapped in place for
     another value, yet that still appear elsewhere — likely stale restatements (value_changes.py);
  2. declared changes (--change OLD=NEW, repeatable): every line that still contains OLD;
  3. which sections were edited and which were not, so re-running roles know where to look;
  4. sentences whose claim got stronger: hedges dropped, boosters added (claim_strength.py);
  5. when both arguments are workspaces: the earlier panel's issues that are not minor, to be
     re-checked first (late_findings.py), and <new>/previous.json naming the earlier workspace, so
     that consolidate_review.py marks issues raised late on text the earlier panel already read.

Each argument is a review workspace (made by prepare_review.py) or a Markdown file.

    python impact_review.py review/2026-09-28 review/2026-10-15
    python impact_review.py old.md new.md --change "OLS=SEM" --change "0.81=0.78"

Writes <new>/impact.md when <new> is a workspace, otherwise prints the report.
Exit status 1 if a stale candidate, a surviving declared OLD value, or a claim made stronger is
found, 0 otherwise; 2 on a usage error, an input that cannot be read (including an earlier
findings_final.json that exists but is not valid), or an impact.md or previous.json that cannot
be written (one line on stderr).
"""

import difflib
import os
import sys
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from claim_strength import bagian_klaim, menguat  # noqa: E402
from late_findings import (RuangKerjaLamaTakTerbaca, bagian_isu_lama,  # noqa: E402
                           catat_ruang_lama)
from prepare_review import bagian  # noqa: E402
from value_changes import (bagian_basi, bagian_hilang_muncul, bandingkan_nilai,  # noqa: E402
                           batas_badan, mengandung)


def muat(p):
    if os.path.isdir(p):
        p = os.path.join(p, "manuscript.md")
    with open(p, encoding="utf-8") as f:
        return f.read().splitlines()


def seksi_untuk(no, seksi):
    kandidat = [s for s in seksi if s["start"] <= no <= s["end"]]
    return kandidat[-1]["title"] if kandidat else "(before first heading)"


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    argumen = baca_argumen(argv)
    if argumen is None:
        print(__doc__)
        return 2
    try:
        return jalankan(*argumen)
    except RuangKerjaLamaTakTerbaca as e:
        print(f"impact_review: {e}; run consolidate_review.py on it again", file=sys.stderr)
    except (OSError, UnicodeDecodeError) as e:
        print(f"impact_review: {e}", file=sys.stderr)
    return 2


def jalankan(jalur_lama, jalur_baru, ubah):
    lama, baru = muat(jalur_lama), muat(jalur_baru)
    L = [f"# Revision impact: {jalur_lama} -> {jalur_baru}", ""]
    if os.path.isdir(jalur_lama) and os.path.isdir(jalur_baru):
        L += bagian_isu_lama(jalur_lama)
        catat_ruang_lama(jalur_baru, jalur_lama)
    laporan, masalah, ringkasan = telaah_revisi(lama, baru, ubah)
    keluarkan(jalur_baru, "\n".join(L + laporan) + "\n", ringkasan)
    return 1 if masalah else 0


def baca_argumen(argv):
    """Returns (old, new, declared (OLD, NEW) pairs), or None on a usage error."""
    ubah, sisa = [], []
    i = 0
    while i < len(argv):
        if argv[i] == "--change" and i + 1 < len(argv) and "=" in argv[i + 1]:
            ubah.append(tuple(argv[i + 1].split("=", 1)))
            i += 2
        else:
            sisa.append(argv[i])
            i += 1
    return (sisa[0], sisa[1], ubah) if len(sisa) == 2 else None


def telaah_revisi(lama, baru, ubah):
    """Returns (report lines, problem count, one-line summary)."""
    seksi = bagian(baru)
    badan_baru = baru[:batas_badan(baru)]

    def lokasi(dicari):
        return [f"L{no} ({seksi_untuk(no, seksi)})" for no, b in enumerate(badan_baru, 1)
                if mengandung(b, dicari)]

    langkah = difflib.SequenceMatcher(None, lama, baru, autojunk=False).get_opcodes()
    disunting = suntingan_per_seksi(langkah, seksi)
    perubahan = bandingkan_nilai(lama, baru, langkah)
    pasangan = menguat(lama[:batas_badan(lama)], badan_baru)
    laporan = (bagian_perubahan(ubah, lokasi) + bagian_basi(perubahan, lokasi) + [""]
               + bagian_klaim(pasangan) + bagian_seksi(seksi, disunting)
               + bagian_hilang_muncul(perubahan))
    tersisa = sum(bool(lokasi(lama_nilai)) for lama_nilai, _ in ubah)
    masalah = tersisa + len(perubahan.basi) + len(pasangan)
    jumlah_disunting = sum(1 for s in seksi if disunting[s["title"]])
    ringkasan = (f"{len(perubahan.basi)} value(s) changed in some places but not others, "
                 f"{jumlah_disunting} of {len(seksi)} sections edited, "
                 f"{len(pasangan)} claim(s) made stronger")
    return laporan, masalah, ringkasan


def suntingan_per_seksi(langkah, seksi):
    disunting = Counter()
    for op, _, _, j1, j2 in langkah:
        if op in ("replace", "insert"):
            disunting.update(seksi_untuk(no, seksi) for no in range(j1 + 1, j2 + 1))
        elif op == "delete":
            disunting[seksi_untuk(max(j1, 1), seksi)] += 1
    return disunting


def bagian_perubahan(ubah, lokasi):
    if not ubah:
        return []
    L = ["## Declared changes", ""]
    for lama_nilai, baru_nilai in ubah:
        tinggal = lokasi(lama_nilai)
        sisa = f"OLD still at {', '.join(tinggal)}" if tinggal else "OLD no longer appears"
        L.append(f"- `{lama_nilai}` -> `{baru_nilai}`: {sisa}; "
                 f"NEW at {len(lokasi(baru_nilai))} line(s)")
    return L + [""]


def bagian_seksi(seksi, disunting):
    L = ["", "## Sections edited", "", "| Section | Lines changed |", "|---|---|"]
    L += [f"| {s['title']} | {disunting[s['title']]} |" for s in seksi if disunting[s["title"]]]
    tidak = [s["title"] for s in seksi if not disunting[s["title"]]]
    if tidak:
        L += ["", "Not edited: " + "; ".join(tidak) + ". A claim restated here from an edited "
              "section did not change with it."]
    return L


def keluarkan(jalur_baru, teks, ringkasan):
    if not os.path.isdir(jalur_baru):
        sys.stdout.write(teks)
        return
    keluar = os.path.join(jalur_baru, "impact.md")
    with open(keluar, "w", encoding="utf-8") as f:
        f.write(teks)
    print(f"{ringkasan}\nreport: {keluar}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
