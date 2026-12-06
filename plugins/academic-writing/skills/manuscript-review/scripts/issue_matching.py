"""Match the issue clusters of an earlier consolidated review to a later one.

sama() says whether two clusters are the same issue: by quote overlap, or by title/problem wording
in the same dimension; line numbers are not used, because revision moves lines. kata() is the word
set that wording comparison uses, and the one consolidate_review.py clusters by. cocokkan() sorts
every earlier cluster into still open, resolved, not re-checked (none of its roles ran again), or
dropped without a text change: no later match and its roles re-ran, yet its quoted passage is still
in the revised manuscript, so the issue was talked away rather than fixed. Without the revised
manuscript lines that last guard is skipped. diff_review.py reports the result; late_findings.py
uses sama().
"""

import re
from typing import NamedTuple

from verify_quotes import normal, verifikasi


class Pencocokan(NamedTuple):
    selesai: list
    terbuka: list
    belum: list
    muncul: list
    tanpa_ubahan: list


def kata(t):
    return {w for w in re.findall(r"[a-z]{4,}", t.lower())}


def sama(a, b):
    qa, qb = normal(a.get("quote", "")).lower(), normal(b.get("quote", "")).lower()
    if len(qa) >= 12 and len(qb) >= 12 and (qa in qb or qb in qa):
        return True
    ka = kata(a["title"] + " " + a.get("problem", ""))
    kb = kata(b["title"] + " " + b.get("problem", ""))
    return a.get("dimension") == b.get("dimension") and bool(ka and kb) and len(ka & kb) / len(ka | kb) >= 0.35


def cocokkan(lama, baru, baris_baru=None):
    muncul = list(baru["clusters"])
    dijalankan = set(baru.get("roles_run") or {r for c in baru["clusters"] for r in c["roles"]})
    selesai, terbuka, belum, tanpa_ubahan = [], [], [], []
    for a in lama["clusters"]:
        pasangan = next((b for b in muncul if sama(a, b)), None)
        if pasangan:
            terbuka.append((a, pasangan))
            muncul.remove(pasangan)
        elif set(a["roles"]) & dijalankan:
            (tanpa_ubahan if kutipan_utuh(a, baris_baru) else selesai).append(a)
        else:
            belum.append(a)  # no role that raised it ran again, so it cannot count as resolved
    return Pencocokan(selesai, terbuka, belum, muncul, tanpa_ubahan)


def kutipan_utuh(klaster, baris):
    return baris is not None and verifikasi(klaster, baris)[0]
