"""Write report.md, the author's view of a consolidated review workspace.

Order: submission readiness, decision, scorecard, machine blockers, issues raised by two or more
roles, issues raised by one role, issues raised late (text the previous full panel already read;
not counted unless critical, see late_findings.py), the devil's advocate's counter-argument, the
revision roadmap (counted issues only), questions not assessable, absence claims the manuscript
may contradict and absence claims without search terms (grounding/laporan_ketiadaan.py), findings
set aside, schema errors. An issue entry ends with a "Check." line when its absent terms occur in
the manuscript and a "Suggested search." line when it carries a literature_query.

Konsolidasi is what consolidate_review.py hands to this writer and to findings_final.json.
"""

import os
from typing import NamedTuple

from decision_rules import semua_lolos
from grounding import bagian_ketiadaan, baris_cek
from late_findings import terhitung
from review_schema import DIMENSIONS, kueri_sah
from review_workspace import Panel, RuangKerja
from verify_quotes import normal

PERINGATAN_BELUM_SIAP = ("Do not submit to the target journal yet. A revision decision below says "
                         "how much work the paper needs; this section says whether an editor is "
                         "likely to send it to reviewers.\n")
PENGANTAR_TERLAMBAT = ("These passages were present, unchanged, when the previous full panel "
                       "reviewed the manuscript, so they do not move the decision or readiness. "
                       "Fix them if cheap; otherwise answer them in the response letter.")
AKHIRAN_KRITIS_TERLAMBAT = " (late — counts because critical)"
SELISIH_TIDAK_SEPAKAT = 2
PANJANG_KUTIPAN_ENTRI = 300
PANJANG_KUTIPAN_DISISIHKAN = 120
AKHIRAN_SARAN_PENCARIAN = " (verify with check_literature_leads.py before citing anything)"


class Konsolidasi(NamedTuple):
    ruang: RuangKerja
    panel: Panel
    klaster: list
    tak_terverifikasi: list
    galat: list
    keputusan: str
    alasan: list
    syarat_siap: list
    jalur_lama: str | None
    terlambat: set


def tulis_laporan(konsolidasi):
    L = kepala(konsolidasi) + bagian_kesiapan(konsolidasi.syarat_siap)
    L += [f"## Decision: {konsolidasi.keputusan}\n"] + [f"- {a}" for a in konsolidasi.alasan]
    L += bagian_skor(konsolidasi.panel.skor) + bagian_pemblokir(konsolidasi.ruang.mesin)
    L += bagian_isu(konsolidasi.klaster)
    if konsolidasi.panel.sanggahan:
        L += ["\n## Strongest counter-argument (devil's advocate)\n",
              konsolidasi.panel.sanggahan + "\n"]
    L += bagian_peta_jalan(konsolidasi.klaster) + lampiran(konsolidasi)
    with open(os.path.join(konsolidasi.ruang.jalur, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def kepala(konsolidasi):
    meta = konsolidasi.ruang.meta
    peran = ", ".join(sorted({r for c in konsolidasi.klaster for r in c["roles"]}))
    return [f"# Review report\n\nManuscript: `{meta.get('source', '')}`  ",
            f"SHA-256: `{meta.get('sha256', '')[:16]}…` · {meta.get('words', 0)} words · "
            f"roles: {peran}\n"]


def bagian_kesiapan(syarat_siap):
    lolos = semua_lolos(syarat_siap)
    L = [f"## Submission readiness: {'READY' if lolos else 'NOT READY'}\n"]
    if not lolos:
        L.append(PERINGATAN_BELUM_SIAP)
    L.append("| Condition | Result | Detail |\n|---|---|---|")
    L += [f"| {k} | {'pass' if ok else 'FAIL'} | {d} |" for k, ok, d in syarat_siap]
    return L + [""]


def bagian_skor(skor):
    L = ["\n## Scorecard (1–5, median across roles)\n",
         "| Dimension | Median | Range | Note |\n|---|---|---|---|"]
    for d in (d for d in DIMENSIONS if d in skor):
        v = skor[d]
        catatan = "reviewers disagree" if v["max"] - v["min"] >= SELISIH_TIDAK_SEPAKAT else ""
        L.append(f"| {d} | {v['median']:.1f} | {v['min']}–{v['max']} | {catatan} |")
    return L


def bagian_pemblokir(mesin):
    berat = [m for m in mesin if m["weight"] == "heavy"]
    if not berat:
        return []
    return (["\n## Submission blockers (machine checks)\n"]
            + [f"- L{m['line']}: {m['message']}" for m in berat])


def bagian_isu(kl):
    dihitung = [c for c in kl if terhitung(c)]
    lambat = [c for c in kl if not terhitung(c)]
    konsensus = [c for c in dihitung if c["consensus"] >= 2]
    tunggal = [c for c in dihitung if c["consensus"] == 1]
    L = []
    for judul, daftar in (("Issues raised by two or more roles", konsensus),
                          ("Issues raised by one role", tunggal)):
        if daftar:
            L += [f"\n## {judul}\n"] + [baris for c in daftar for baris in entri_klaster(c)]
    if lambat:
        L += [f"\n## Raised late: text the previous full panel already read ({len(lambat)})\n",
              PENGANTAR_TERLAMBAT + "\n"] + [baris for c in lambat for baris in entri_klaster(c)]
    return L


def entri_klaster(c):
    akhiran = AKHIRAN_KRITIS_TERLAMBAT if c.get("late") and terhitung(c) else ""
    kueri = c.get("literature_query")
    saran = ([f"**Suggested search.** {kueri}{AKHIRAN_SARAN_PENCARIAN}\n"]
             if kueri_sah(kueri) else [])
    return [f"### [{c['severity'].upper()}] {c['title']}{akhiran}\n",
            f"L{c['line']} · {c['section']} · {c['dimension']} · roles: {', '.join(c['roles'])}"
            f" · confidence: {c.get('confidence', 'n/a')}\n",
            f"> {normal(c['quote'])[:PANJANG_KUTIPAN_ENTRI]}\n",
            f"**Problem.** {c['problem']}\n\n**Fix.** {c['fix']}\n"] + baris_cek(c) + saran


def bagian_peta_jalan(kl):
    dihitung = [c for c in kl if terhitung(c)]
    L = ["\n## Revision roadmap\n"]
    L += [f"{i}. **{c['title']}** ({c['severity']}, L{c['line']}, {c['section']}) — {c['fix']}"
          for i, c in enumerate([c for c in dihitung if c["severity"] != "minor"], 1)]
    kecil = [c for c in dihitung if c["severity"] == "minor"]
    if kecil:
        L.append(f"\nPlus {len(kecil)} minor issue(s) listed above.")
    return L


def lampiran(konsolidasi):
    L = []
    if konsolidasi.panel.tak_nilai:
        L += ["\n## Not assessable from the manuscript\n",
              "Questions a role could not answer because an input was absent. They were not "
              "checked, so they did not pass either.\n"]
        L += [f"- ({n['role']}) {n['question']} — missing: {n['missing']}"
              for n in konsolidasi.panel.tak_nilai]
    L += bagian_ketiadaan(konsolidasi.klaster)
    if konsolidasi.tak_terverifikasi:
        L += ["\n## Findings set aside: quote not found in the manuscript\n",
              "These do not count toward the decision. Re-check or discard.\n"]
        L += [f"- ({t['role']}) {t['title']} — quote: "
              f"\"{normal(t['quote'])[:PANJANG_KUTIPAN_DISISIHKAN]}\""
              for t in konsolidasi.tak_terverifikasi]
    if konsolidasi.galat:
        L += ["\n## Schema errors\n"] + [f"- {g}" for g in konsolidasi.galat]
    return L
