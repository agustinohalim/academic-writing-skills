"""Compare two consolidated reviews of the same manuscript (before and after revision).

Each argument is a workspace consolidated by consolidate_review.py. Issues from the earlier
review are matched to the later one by issue_matching.py (quote overlap or title/problem wording;
line numbers are not used, because revision moves lines).

    python diff_review.py review/2026-09-28 review/2026-10-15

Writes <new>/diff.md and prints a summary: resolved, dropped without a text change, still open,
not re-checked, new on revised text, raised late on unchanged text (the later cluster's "late"
flag, set by consolidate_review.py when it knew the earlier workspace), and score changes. Issues
whose raising roles did not run in the later review are reported as not re-checked, never as
resolved. An issue that no longer appears although the passage it quoted is unchanged in the
later workspace's frozen manuscript.md is reported as dropped without a text change, not as
resolved; without a readable frozen copy the check is skipped with a one-line note. Readiness and the
decision are reported as consolidate_review.py judged them. Exit status 1 if any earlier critical
or major issue is still open or not re-checked; 2 on a usage error, a workspace without a readable
findings_final.json (run consolidate_review.py on it first), or a diff.md that cannot be written
(one line on stderr). Issues dropped without a text change do not change the exit status:
that section is for the author to check.
"""

import json
import os
import sys

from issue_matching import cocokkan, kata, sama  # noqa: F401  kata, sama re-exported for old callers
from review_schema import BERKAS_FINAL, RANK

SERIUS = ("critical", "major")
NASKAH_BEKU = "manuscript.md"
PERINGATAN_TANPA_UBAHAN = ("The passage these issues quote is unchanged in the revision; resolved "
                           "only if the revision added evidence elsewhere. Check before counting it "
                           "as fixed.")


class BelumDikonsolidasi(Exception):
    def __init__(self, ws):
        super().__init__(f"{ws}: no readable {BERKAS_FINAL}; run consolidate_review.py on it first")
        self.ws = ws


def muat(ws):
    try:
        with open(os.path.join(ws, BERKAS_FINAL), encoding="utf-8") as f:
            final = json.load(f)
    except (OSError, ValueError) as e:
        raise BelumDikonsolidasi(ws) from e
    if not isinstance(final, dict):
        raise BelumDikonsolidasi(ws)
    return final


def baris_revisi(ws):
    """The frozen manuscript's lines, or None when it is missing or unreadable (main notes it)."""
    try:
        with open(os.path.join(ws, NASKAH_BEKU), encoding="utf-8") as f:
            return f.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return None


def siap(r):
    if "ready" not in r:
        return "not judged"
    return "READY" if r["ready"] else "NOT READY"


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        lama, baru = muat(argv[0]), muat(argv[1])
    except BelumDikonsolidasi as e:
        print(f"diff_review: {e}", file=sys.stderr)
        return 2
    baris_baru = baris_revisi(argv[1])
    if baris_baru is None:
        print(f"note: {os.path.join(argv[1], NASKAH_BEKU)} missing or unreadable; "
              "dropped-without-a-text-change check skipped")
    cocok = cocokkan(lama, baru, baris_baru)
    L = [f"# Re-review: {argv[0]} -> {argv[1]}", "",
         f"Decision: **{lama['decision']}** -> **{baru['decision']}**", "",
         f"Submission readiness: **{siap(lama)}** -> **{siap(baru)}**", ""]
    L += bagian_skor(lama, baru, len(cocok.selesai)) + bagian_isu(cocok)
    try:
        with open(os.path.join(argv[1], "diff.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(L) + "\n")
    except OSError as e:
        print(f"diff_review: cannot write {e.filename}: {e.strerror}", file=sys.stderr)
        return 2
    print(ringkasan(lama, baru, cocok, os.path.join(argv[1], "diff.md")))
    return 1 if serius_tersisa(cocok) else 0


def serius_tersisa(cocok):
    return [a for a in [a for a, _ in cocok.terbuka] + cocok.belum if a["severity"] in SERIUS]


def ringkasan(lama, baru, cocok, laporan):
    lambat = sum(1 for b in cocok.muncul if b.get("late"))
    return (f"{lama['decision']} -> {baru['decision']}: {len(cocok.selesai)} resolved, "
            f"{len(cocok.terbuka)} still open, {len(cocok.belum)} not re-checked, "
            f"{len(cocok.muncul)} new ({lambat} raised late); "
            f"dropped without a text change: {len(cocok.tanpa_ubahan)}; "
            f"{len(serius_tersisa(cocok))} critical/major unresolved\n"
            f"report: {laporan}")


def bagian_skor(lama, baru, jumlah_selesai):
    dimensi = sorted(set(lama["scores"]) | set(baru["scores"]))
    median = {d: tuple(r["scores"].get(d, {}).get("median") for r in (lama, baru)) for d in dimensi}
    sig_lama, sig_baru = median.get("significance", (None, None))
    L = []
    if jumlah_selesai and sig_lama is not None and sig_baru is not None and sig_baru <= sig_lama:
        L += [f"> {jumlah_selesai} issue(s) resolved, but median significance did not rise "
              f"({sig_lama} -> {sig_baru}). Fixing issues improved the paper's rigour, not the "
              "reason an editor would send it out. See journal-targeting, 'When to leave the "
              "ladder'.", ""]
    L += ["## Scores", "", "| Dimension | Before | After | Change |", "|---|---|---|---|"]
    for d, (sebelum, sesudah) in median.items():
        ubah = f"{sesudah - sebelum:+.1f}" if sebelum is not None and sesudah is not None else ""
        tampil = ["-" if s is None else s for s in (sebelum, sesudah)]
        L.append(f"| {d} | {tampil[0]} | {tampil[1]} | {ubah} |")
    return L


def bagian_isu(cocok):
    direvisi = [b for b in cocok.muncul if not b.get("late")]
    lambat = [b for b in cocok.muncul if b.get("late")]
    return (["", f"## Resolved ({len(cocok.selesai)})", ""]
            + [f"- [{a['severity']}] {a['title']}" for a in cocok.selesai]
            + bagian_tanpa_ubahan(cocok.tanpa_ubahan)
            + ["", f"## Still open ({len(cocok.terbuka)})", ""]
            + [f"- [{a['severity']} -> {b['severity']}] {b['title']} (now L{b['line']})"
               for a, b in cocok.terbuka]
            + ["", f"## Not re-checked ({len(cocok.belum)}): the roles that raised these did not "
               "run again", ""]
            + [f"- [{a['severity']}] {a['title']} (roles: {', '.join(a['roles'])})"
               for a in cocok.belum]
            + ["", f"## New on revised text ({len(direvisi)})", ""]
            + [f"- [{b['severity']}] {b['title']} (L{b['line']})" for b in direvisi]
            + ["", f"## Raised late on unchanged text ({len(lambat)}): not counted unless "
               "critical", ""]
            + [f"- [{b['severity']}] {b['title']} (L{b['line']})" for b in lambat])


def bagian_tanpa_ubahan(klaster):
    urut = sorted(klaster, key=lambda a: RANK[a["severity"]])
    return (["", f"## Dropped without a text change ({len(klaster)})", ""]
            + ([PERINGATAN_TANPA_UBAHAN, ""] if klaster else [])
            + [f"- [{a['severity']}] {a['title']} (roles: {', '.join(a['roles'])})" for a in urut])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
