"""Check the literature a review panel suggested against OpenAlex before citing any of it.

A role without search tools that writes "closely related work on X is missing" may be describing
work that does not exist. A finding can carry "literature_query" (2-15 words); for each counted
issue cluster of a consolidated workspace (late non-critical clusters excluded) this runs that
query as an OpenAlex article search and reports what it found. A suggestion with zero hits is
listed as unverified: do not add a citation for it.

Options:
  --limit N              results listed per suggestion, at least 1 (default 5)
  --from-year Y          only works published from year Y
  --cache cache.json     API responses reused between runs
  --openalex-key KEY     default: environment variable OPENALEX_API_KEY
  --mailto ADDRESS       sent to OpenAlex only when given
  --delay 0.2            seconds between requests
  --out leads.md         default: <workspace>/literature_leads.md
  --json leads.json      the suggestions and their results as JSON

Usage:
    python check_literature_leads.py review/2026-12-08
    python check_literature_leads.py review/2026-12-08 --from-year 2015 --cache .openalex_cache.json

Exit status: 0 report written (zero-hit suggestions are listed, not an error); 1 network error
(one line on stderr, nothing written); 2 usage error (one line on stderr): no workspace
consolidated by consolidate_review.py at the path, a bad option or a --limit below 1, an
unreadable cache, or an output that cannot be written (the outputs this run wrote are removed).
"""

import argparse
import datetime
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "..", "scientific-article-writing", "scripts"))
from diff_review import BelumDikonsolidasi, muat  # noqa: E402
from grounding import (GalatPustaka, HasilSaran, KeluaranGagal, PemakaianSalah,  # noqa: E402
                       data_json, jumlah_ditemukan, kumpulkan_saran, laporan_md)
from literature_search import (NetworkError, SearchInputError, build_filter,  # noqa: E402
                               configure_network, load_cache, save_cache, search_works)
from markdown_output import write_markdown  # noqa: E402
from review_workspace import RuangKerjaTakSiap, baca_panel, muat_ruang_kerja  # noqa: E402

BATAS_BAWAAN = 5
JEDA_BAWAAN = 0.2
BERKAS_LAPORAN = "literature_leads.md"
JENIS_KARYA = "article"
GALAT_PEMAKAIAN = (GalatPustaka, BelumDikonsolidasi, RuangKerjaTakSiap, SearchInputError)


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        argumen = baca_argumen(argv)
        hasil = jalankan(argumen)
    except NetworkError as e:
        print(f"check_literature_leads: OpenAlex request failed: {e}", file=sys.stderr)
        return 1
    except GALAT_PEMAKAIAN as e:
        print(f"check_literature_leads: {e}", file=sys.stderr)
        return 2
    print(ringkasan(hasil, argumen.out))
    return 0


class PenguraiSatuBaris(argparse.ArgumentParser):
    def error(self, message):
        raise PemakaianSalah(message)


def batas_positif(teks):
    """--limit as a whole number of at least 1."""
    if not teks.isdigit() or int(teks) < 1:
        raise argparse.ArgumentTypeError(f"must be a whole number of at least 1, got {teks!r}")
    return int(teks)


def baca_argumen(argv):
    """The parsed options; the workspace is the one positional argument."""
    pengurai = PenguraiSatuBaris(description=__doc__.splitlines()[0])
    pengurai.add_argument("workspace", help="workspace consolidated by consolidate_review.py")
    pengurai.add_argument("--limit", type=batas_positif, default=BATAS_BAWAAN)
    pengurai.add_argument("--from-year", type=int)
    pengurai.add_argument("--cache")
    pengurai.add_argument("--openalex-key", default=os.environ.get("OPENALEX_API_KEY"))
    pengurai.add_argument("--mailto")
    pengurai.add_argument("--delay", type=float, default=JEDA_BAWAAN)
    pengurai.add_argument("--out")
    pengurai.add_argument("--json")
    argumen = pengurai.parse_args(argv)
    argumen.out = argumen.out or os.path.join(argumen.workspace, BERKAS_LAPORAN)
    return argumen


def jalankan(argumen):
    """Loads the suggestions, searches them all, then writes; returns the HasilSaran list."""
    daftar_saran = muat_saran(argumen.workspace)
    configure_network(argumen.openalex_key, argumen.mailto, argumen.delay)
    cache = load_cache(argumen.cache)
    hasil = cari_semua(daftar_saran, argumen, cache)
    save_cache(argumen.cache, cache)
    tulis_keluaran(argumen, hasil, datetime.date.today().isoformat())
    return hasil


def muat_saran(ws):
    """The Saran list of a consolidated workspace (findings_final.json plus the role files)."""
    final = muat(ws)
    panel, _ = baca_panel(muat_ruang_kerja(ws)[0])
    return kumpulkan_saran(final.get("clusters") or [], panel.temuan)


def cari_semua(daftar_saran, argumen, cache):
    """One HasilSaran per suggestion, searched before anything is written."""
    penyaring = build_filter(argumen.from_year, None, JENIS_KARYA)
    return [HasilSaran(saran, *search_works(saran.kueri, penyaring, argumen.limit, cache))
            for saran in daftar_saran]


def tulis_keluaran(argumen, hasil, tanggal):
    """Writes the report and, with --json, the JSON; raises KeluaranGagal on a failed write."""
    keluaran = [(argumen.out, laporan_md(hasil, tanggal))]
    if argumen.json:
        keluaran.append((argumen.json, json.dumps(data_json(hasil, tanggal), ensure_ascii=False,
                                                  indent=1)))
    tertulis = []
    try:
        for jalur, isi in keluaran:
            write_markdown(jalur, isi)
            tertulis.append(jalur)
    except OSError as e:
        raise KeluaranGagal(e, hapus_tertulis(tertulis)) from e


def hapus_tertulis(tertulis):
    """Removes the outputs this run wrote; returns those that could not be removed."""
    tersisa = []
    for jalur in tertulis:
        try:
            os.remove(jalur)
        except OSError:
            tersisa.append(jalur)
    return tersisa


def ringkasan(hasil, jalur):
    return (f"{jumlah_ditemukan(hasil)}/{len(hasil)} literature suggestions found published work; "
            f"report: {jalur}")


if __name__ == "__main__":
    sys.exit(main())
