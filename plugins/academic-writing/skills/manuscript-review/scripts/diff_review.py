"""Compare two consolidated reviews of the same manuscript (before and after revision).

Each argument is a workspace consolidated by consolidate_review.py. Issues from the earlier
review are matched to the later one by quote overlap or by title/problem wording; line numbers
are not used, because revision moves lines.

    python diff_review.py review/2026-09-28 review/2026-10-15

Writes <new>/diff.md and prints a summary: resolved, still open, not re-checked, new on revised
text, raised late on unchanged text (the later cluster's "late" flag, set by consolidate_review.py
when it knew the earlier workspace), and score changes. Issues whose raising roles did not run in
the later review are reported as not re-checked, never as resolved. Exit status 1 if any earlier
critical or major issue is still open or not re-checked; 2 on a usage error, a workspace without
a readable findings_final.json (run consolidate_review.py on it first), or a diff.md that cannot
be written (one line on stderr).

kata() is also the word set consolidate_review.py clusters by.
"""

import json
import os
import re
import sys
from typing import NamedTuple

from review_schema import BERKAS_FINAL
from verify_quotes import normal

SERIUS = ("critical", "major")


class Pencocokan(NamedTuple):
    selesai: list
    terbuka: list
    belum: list
    muncul: list


class BelumDikonsolidasi(Exception):
    def __init__(self, ws):
        super().__init__(f"{ws}: no readable {BERKAS_FINAL}; run consolidate_review.py on it first")
        self.ws = ws


def muat(ws):
    try:
        with open(os.path.join(ws, BERKAS_FINAL), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        raise BelumDikonsolidasi(ws) from e


def kata(t):
    return {w for w in re.findall(r"[a-z]{4,}", t.lower())}


def sama(a, b):
    qa, qb = normal(a.get("quote", "")).lower(), normal(b.get("quote", "")).lower()
    if len(qa) >= 12 and len(qb) >= 12 and (qa in qb or qb in qa):
        return True
    ka = kata(a["title"] + " " + a.get("problem", ""))
    kb = kata(b["title"] + " " + b.get("problem", ""))
    return a.get("dimension") == b.get("dimension") and bool(ka and kb) and len(ka & kb) / len(ka | kb) >= 0.35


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
    cocok = cocokkan(lama, baru)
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
    serius = [a for a in [a for a, _ in cocok.terbuka] + cocok.belum if a["severity"] in SERIUS]
    lambat = sum(1 for b in cocok.muncul if b.get("late"))
    print(f"{lama['decision']} -> {baru['decision']}: {len(cocok.selesai)} resolved, "
          f"{len(cocok.terbuka)} still open, {len(cocok.belum)} not re-checked, "
          f"{len(cocok.muncul)} new ({lambat} raised late); "
          f"{len(serius)} critical/major unresolved\n"
          f"report: {os.path.join(argv[1], 'diff.md')}")
    return 1 if serius else 0


def cocokkan(lama, baru):
    muncul = list(baru["clusters"])
    dijalankan = set(baru.get("roles_run") or {r for c in baru["clusters"] for r in c["roles"]})
    selesai, terbuka, belum = [], [], []
    for a in lama["clusters"]:
        pasangan = next((b for b in muncul if sama(a, b)), None)
        if pasangan:
            terbuka.append((a, pasangan))
            muncul.remove(pasangan)
        elif set(a["roles"]) & dijalankan:
            selesai.append(a)
        else:
            belum.append(a)  # no role that raised it ran again, so it cannot count as resolved
    return Pencocokan(selesai, terbuka, belum, muncul)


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


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
