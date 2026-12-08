"""Consolidate a review panel's findings into one report.

Reads a workspace made by prepare_review.py after the reviewer roles have written
findings/<role>.json, then:

  1. validates every file against the schema (references/finding-schema.md);
  2. verifies each quote against the frozen manuscript and corrects its line number —
     findings whose quote is not in the manuscript are kept apart and do not count;
  3. clusters findings raised by several roles about the same passage (consensus); each cluster
     carries absence_found, the "absent" terms of its members that the manuscript does mention
     (reported for the author to check; the cluster still counts);
  4. with a previous workspace (--previous, else <ws>/previous.json written by impact_review.py),
     marks issues raised late on text the previous full panel already read; late issues that are
     not critical do not count toward the decision or readiness (late_findings.py);
  5. aggregates the seven dimension scores (median and spread; spread >= 2 = disagreement);
  6. applies the decision rules (references/decision-rules.md);
  7. lists the questions roles marked not assessable (a missing input is not a pass);
  8. judges submission readiness, separately from the decision (see below);
  9. writes report.md (for the author) and findings_final.json (for diff_review.py).

The decision says how much revision the paper needs; readiness says whether it should go to the
named journal now. They differ on purpose: a "Major revision" reached by fixing critical
issues can still be a paper whose contribution an editor will not send to reviewers. Readiness
needs all of: all five roles ran (medians from a partial re-check are not a panel); decision
not "Reject in current form"; the editor role's desk verdict
"send_to_review"; median significance and originality at least MIN_SIGNIFICANCE and
MIN_ORIGINALITY; fit evidence for the target journal in the workspace (journal_fit.md); no heavy
machine finding.

Usage:
    python consolidate_review.py review/2026-09-28
    python consolidate_review.py review/2026-10-15 --previous review/2026-09-28
Exit status: 0 report written, 1 schema errors or an unreadable previous workspace (report still
written for valid files), 2 usage: no workspace prepared by prepare_review.py at the path, or the
report could not be written (one line on stderr).
"""

import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from decision_rules import jumlah_berat, kesiapan, putuskan, semua_lolos  # noqa: E402
from grounding import gabung_ketiadaan  # noqa: E402
from issue_matching import kata  # noqa: E402
from late_findings import (RuangKerjaLamaTakTerbaca, ruang_lama, tandai_klaster,  # noqa: E402
                           terhitung, terlambat)
from review_report import Konsolidasi, tulis_laporan  # noqa: E402
from review_schema import BERKAS_FINAL, RANK  # noqa: E402
from review_workspace import RuangKerjaTakSiap, baca_panel, muat_ruang_kerja  # noqa: E402
# thesis-audit/scripts/report_audit.py imports verifikasi (and normal) from this module.
from verify_quotes import normal, verifikasi  # noqa: E402,F401


def mirip(a, b):
    if a["line"] and b["line"] and abs(a["line"] - b["line"]) <= 3:
        qa, qb = normal(a["quote"]), normal(b["quote"])
        if qa in qb or qb in qa:
            return True
        ka, kb = kata(a["title"] + " " + a["problem"]), kata(b["title"] + " " + b["problem"])
        if ka and kb and len(ka & kb) / len(ka | kb) >= 0.25:
            return True
    return False


def klaster(temuan, gabungan=None):
    """Clusters findings matched by mirip() or grouped by the orchestrator's `gabungan` "role:id" lists (SKILL.md step 4)."""
    induk = list(range(len(temuan)))

    def akar(i):
        while induk[i] != i:
            induk[i] = induk[induk[i]]
            i = induk[i]
        return i

    def satukan(i, j):
        induk[akar(i)] = akar(j)

    for i in range(len(temuan)):
        for j in range(i):
            if mirip(temuan[i], temuan[j]):
                satukan(i, j)
    indeks = {t["uid"]: i for i, t in enumerate(temuan)}
    for grup in gabungan or []:
        ada = [indeks[u] for u in grup if u in indeks]
        for i in ada[1:]:
            satukan(i, ada[0])
    peta = {}
    for i, t in enumerate(temuan):
        peta.setdefault(akar(i), []).append(t)
    kelompok = list(peta.values())
    hasil = []
    for k in kelompok:
        utama = min(k, key=lambda t: (RANK[t["severity"]], -len(t["problem"])))
        peran = sorted({t["role"] for t in k})
        hasil.append({**utama, "roles": peran, "consensus": len(peran),
                      "severity": min((t["severity"] for t in k), key=RANK.get),
                      "members": [t["uid"] for t in k], "absence_found": gabung_ketiadaan(k)})
    return sorted(hasil, key=lambda c: (RANK[c["severity"]], -c["consensus"], c["line"] or 0))


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    argumen = baca_argumen(argv)
    if argumen is None:
        print(__doc__)
        return 2
    try:
        konsolidasi = konsolidasikan(*argumen)
    except RuangKerjaTakSiap as e:
        print(f"consolidate_review: {e}", file=sys.stderr)
        return 2
    try:
        tulis_laporan(konsolidasi)
        tulis_final(konsolidasi)
    except OSError as e:
        print(f"consolidate_review: cannot write {e.filename}: {e.strerror}", file=sys.stderr)
        return 2
    print(ringkasan(konsolidasi))
    return 1 if konsolidasi.galat else 0


def baca_argumen(argv):
    """Returns (workspace, --previous workspace or None), or None on a usage error."""
    jalur_diberikan = None
    if "--previous" in argv:
        i = argv.index("--previous")
        if i + 1 >= len(argv):
            return None
        jalur_diberikan = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    return (argv[0], jalur_diberikan) if argv else None


def konsolidasikan(ws, jalur_diberikan):
    ruang, galat = muat_ruang_kerja(ws)
    panel, galat_panel = baca_panel(ruang)
    terverifikasi = [t for t in panel.temuan if t["quote_verified"]]
    kl = klaster(terverifikasi, ruang.gabungan)
    jalur_lama, uid_lambat, galat_lama = penjaga_terlambat(ws, jalur_diberikan, terverifikasi)
    galat += galat_panel + galat_gabungan(ruang.gabungan, panel.temuan) + galat_lama
    tandai_klaster(kl, uid_lambat)
    dihitung = [c for c in kl if terhitung(c)]
    keputusan, alasan = putuskan(dihitung, panel.skor, jumlah_berat(ruang.mesin))
    return Konsolidasi(ruang=ruang, panel=panel, klaster=kl,
                       tak_terverifikasi=[t for t in panel.temuan if not t["quote_verified"]],
                       galat=galat, keputusan=keputusan, alasan=alasan,
                       syarat_siap=kesiapan(keputusan, panel, ruang, galat), jalur_lama=jalur_lama,
                       terlambat=uid_lambat)


def penjaga_terlambat(ws, jalur_diberikan, terverifikasi):
    """Returns (previous workspace or None, late uids, schema errors); unreadable = guard off."""
    try:
        jalur_lama = ruang_lama(ws, jalur_diberikan)
        return jalur_lama, (terlambat(terverifikasi, jalur_lama) if jalur_lama else set()), []
    except RuangKerjaLamaTakTerbaca as e:
        return None, set(), [f"{e} — late-finding guard not applied"]


def galat_gabungan(gabungan, temuan):
    dikenal = {t["uid"] for t in temuan}
    return [f"merges.json: unknown finding '{u}'"
            for grup in gabungan for u in grup if u not in dikenal]


def tulis_final(konsolidasi):
    panel, jalur_lama = konsolidasi.panel, konsolidasi.jalur_lama
    with open(os.path.join(konsolidasi.ruang.jalur, BERKAS_FINAL), "w", encoding="utf-8") as f:
        json.dump({"decision": konsolidasi.keputusan, "ready": semua_lolos(konsolidasi.syarat_siap),
                   "desk_decision": panel.meja,
                   "readiness": [{"condition": k, "passed": ok, "detail": d}
                                 for k, ok, d in konsolidasi.syarat_siap],
                   "scores": panel.skor, "clusters": konsolidasi.klaster,
                   "set_aside": konsolidasi.tak_terverifikasi, "not_assessable": panel.tak_nilai,
                   "roles_run": sorted(panel.peran_jalan),
                   "previous": os.path.abspath(jalur_lama) if jalur_lama else None,
                   "late": sorted(konsolidasi.terlambat)},
                  f, ensure_ascii=False, indent=1)


def ringkasan(konsolidasi):
    kl = konsolidasi.klaster
    siap = "READY" if semua_lolos(konsolidasi.syarat_siap) else "NOT READY"
    tak_dihitung = sum(not terhitung(c) for c in kl)
    lambat = f", {tak_dihitung} late (not counted)" if konsolidasi.jalur_lama else ""
    return (f"{siap} to submit · {konsolidasi.keputusan}: {len(kl)} issue clusters "
            f"({sum(c['consensus'] >= 2 for c in kl)} with consensus), "
            f"{len(konsolidasi.tak_terverifikasi)} set aside (quote not found), "
            f"{len(konsolidasi.galat)} schema error(s){lambat}\n"
            f"report: {os.path.join(konsolidasi.ruang.jalur, 'report.md')}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
