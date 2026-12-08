"""The outputs of check_literature_leads.py: literature_leads.md (one section per suggestion, with
the top results or the zero-hit line) and the --json payload {"date", "database", "suggestions"}.
"""

import verify_references

BASIS_DATA = "OpenAlex"
BARIS_NIHIL = ("No published work found for this query. Treat the suggestion as unverified: do not "
               "add a citation for it, and say in the response letter that a search found none.")
BARIS_TANPA_KUERI = "No issue cluster carries a literature_query; nothing was searched."
KEPALA_TABEL = ["| Title | Year | DOI | Cited by |", "|---|---|---|---|"]


def laporan_md(hasil, tanggal):
    """The Markdown report over every HasilSaran."""
    kepala = [f"# Literature leads: {jumlah_ditemukan(hasil)} of {len(hasil)} suggestions found "
              "published work", "", f"{BASIS_DATA}, {tanggal}", ""]
    isi = [baris for hasil_saran in hasil for baris in bagian_saran(hasil_saran)]
    return "\n".join(kepala + (isi or [BARIS_TANPA_KUERI])).rstrip("\n") + "\n"


def jumlah_ditemukan(hasil):
    """How many suggestions found at least one published work."""
    return sum(hasil_saran.jumlah > 0 for hasil_saran in hasil)


def bagian_saran(hasil_saran):
    saran = hasil_saran.saran
    kepala = [f"## {saran.judul} ({', '.join(saran.peran)}, L{saran.baris})", "",
              f"- Query: {saran.kueri}", f"- Hits: {hasil_saran.jumlah}", ""]
    isi = tabel_hasil(hasil_saran.hasil) if hasil_saran.jumlah else [BARIS_NIHIL]
    return kepala + isi + [""]


def tabel_hasil(baris_hasil):
    """Title, year, DOI and cited-by table of the returned works."""
    return KEPALA_TABEL + [baris_tabel([karya.get("title"), karya.get("year"), karya.get("doi"),
                                        karya.get("cited_by")]) for karya in baris_hasil]


def baris_tabel(nilai):
    sel = ["" if isi is None else verify_references.cell(str(isi)) for isi in nilai]
    return "| " + " | ".join(sel) + " |"


def data_json(hasil, tanggal):
    return {"date": tanggal, "database": BASIS_DATA,
            "suggestions": [butir_json(hasil_saran) for hasil_saran in hasil]}


def butir_json(hasil_saran):
    saran = hasil_saran.saran
    return {"cluster": saran.klaster, "title": saran.judul, "roles": saran.peran,
            "line": saran.baris, "query": saran.kueri, "hits": hasil_saran.jumlah,
            "results": hasil_saran.hasil}
