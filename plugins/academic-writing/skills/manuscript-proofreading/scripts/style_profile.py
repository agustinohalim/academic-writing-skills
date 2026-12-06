"""Compares a draft with the author's own earlier writing, never with a generic norm.

A checker, not a rewriter: `build` measures samples the author wrote before using AI tools
(sentence length and its spread, paragraph length, hedges, boosters, transition openers,
reporting verbs, first person, em dashes, machine-prose marker words, narrative versus
parenthetical citations, passive share) and stores the numbers in a profile. `check` measures a
draft the same way and reports, as light findings, where it falls outside the author's own
per-sample range. It never edits a file and never proposes replacement sentences.

Samples may be .md, .txt, .docx, or .pdf (a PDF needs poppler's pdftotext, or a .txt extract
beside it). Headings, tables, code blocks, blockquotes, HTML comments, figure and table captions,
and everything from the References / Daftar Pustaka heading onward are left out. The profile
stores file names, word counts, and measures only; no sample text.

Usage:
    python style_profile.py build sample1.md sample2.docx sample3.pdf --out profile.json
    python style_profile.py build a.md b.md c.md --out profile.json --lang id
    python style_profile.py check draft.md --profile profile.json
    python style_profile.py check draft.md --profile profile.json --out report.md

Exit status 0 whenever it runs (findings are light), 2 on usage errors, with one line on stderr
naming the file (unreadable sample or draft, unknown extension, a PDF without pdftotext or a .txt
extract, a sample or draft with no prose left after cleaning, missing or malformed profile,
unwritable output).
"""

import argparse
import io
import sys
from collections.abc import Iterable

import profil_gaya


def main(argv: list[str]) -> int:
    argumen = parser().parse_args(argv)
    try:
        return argumen.jalankan(argumen)
    except profil_gaya.BerkasTakTerpakai as galat:
        print(galat, file=sys.stderr)
        return 2


def parser() -> argparse.ArgumentParser:
    pengurai = argparse.ArgumentParser(description="Compare a draft with your own earlier writing.")
    subperintah = pengurai.add_subparsers(dest="perintah", required=True)
    perintah_bangun = subperintah.add_parser("build", help="measure your samples, write a profile")
    perintah_bangun.add_argument("sampel", nargs="+", metavar="sample",
                                 help=".md, .txt, .docx, or .pdf")
    perintah_bangun.add_argument("--out", required=True, help="profile JSON to write")
    perintah_bangun.add_argument("--lang", choices=("en", "id"),
                                 help="default: detected from the samples")
    perintah_bangun.set_defaults(jalankan=bangun)
    perintah_periksa = subperintah.add_parser("check", help="compare a draft with a profile")
    perintah_periksa.add_argument("draf", metavar="draft")
    perintah_periksa.add_argument("--profile", required=True, help="profile JSON from build")
    perintah_periksa.add_argument("--out", help="report file; printed when omitted")
    perintah_periksa.set_defaults(jalankan=periksa)
    return pengurai


def bangun(argumen: argparse.Namespace) -> int:
    prosa = {jalur: profil_gaya.prosa_berkas(jalur) for jalur in argumen.sampel}
    bahasa = argumen.lang or profil_gaya.deteksi_bahasa(teks_prosa(prosa.values()))
    ukuran = [(jalur, profil_gaya.ukur(satu, bahasa)) for jalur, satu in prosa.items()]
    profil = profil_gaya.bangun_profil(ukuran, bahasa)
    profil_gaya.simpan_profil(profil, argumen.out)
    peringatan = profil_gaya.peringatan_tipis(profil)
    if peringatan:
        print(peringatan, file=sys.stderr)
    print(f"profile: {argumen.out} ({len(profil.sampel)} samples, language {bahasa})",
          file=sys.stderr)
    return 0


def periksa(argumen: argparse.Namespace) -> int:
    profil = profil_gaya.muat_profil(argumen.profile)
    prosa = profil_gaya.prosa_berkas(argumen.draf)
    catat_beda_bahasa(profil.bahasa, prosa)
    ukuran = profil_gaya.ukur(prosa, profil.bahasa)
    temuan = profil_gaya.bandingkan(ukuran, profil)
    penanda = profil_gaya.penanda_baru(ukuran, profil)
    tulis_laporan(profil_gaya.laporan(profil, ukuran, temuan, penanda), argumen.out)
    return 0


def teks_prosa(semua_prosa: Iterable[profil_gaya.Prosa]) -> str:
    return " ".join(kalimat.text for prosa in semua_prosa for kalimat in prosa.kalimat)


def catat_beda_bahasa(bahasa_profil: str, prosa: profil_gaya.Prosa) -> None:
    bahasa_draf = profil_gaya.deteksi_bahasa(teks_prosa([prosa]))
    if bahasa_draf != bahasa_profil:
        print(f"note: the draft reads as {bahasa_draf} but the profile is {bahasa_profil}; "
              f"measuring the draft as {bahasa_profil}", file=sys.stderr)


def tulis_laporan(laporan: str, jalur: str | None) -> None:
    if jalur:
        profil_gaya.tulis_teks(jalur, laporan)
        print(f"report: {jalur}", file=sys.stderr)
        return
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(laporan, end="")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
