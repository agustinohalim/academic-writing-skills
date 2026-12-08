"""Sentences whose claim got stronger between two versions of a manuscript.

A revision can turn "comparable to the baseline" into "as good as the baseline" with no new
evidence. Each sentence is scored as boosters minus hedges (PENGUAT, RAGU: lowercase whole-word or
phrase matches); old and new sentences are aligned with difflib, and a pair whose score rose is
reported with the hedges it dropped and the boosters it added. Extend the lexicons here, nowhere
else.

Body lines and sentences come from research-integrity's manuscript_body.body_lines (headings,
blockquotes and HTML comments already blank) and claim_check.sentences.split_sentences (no split
after e.g., i.e., et al., Fig., vs., or inside decimals); table rows are blanked here, since they
are not claims. impact_review.py imports this module and passes body lines with the reference list
already cut (value_changes.batas_badan), so this module never imports impact_review.
calibration/tulisan_ulang counts hedges and boosters over a whole body with hitung_istilah(), the
same matcher istilah() uses.
"""

import difflib
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                                "research-integrity", "scripts"))
from claim_check.sentences import split_sentences  # noqa: E402
from manuscript_body import body_lines  # noqa: E402

RAGU = ("may", "might", "could", "suggest", "suggests", "suggested", "indicate", "indicates",
        "indicated", "appear to", "appears to", "seem to", "seems to", "possibly", "likely",
        "tend to", "tends to", "preliminary", "partly", "partially", "comparable", "similar to",
        "consistent with")
PENGUAT = ("show", "shows", "showed", "demonstrate", "demonstrates", "demonstrated", "reveal",
           "reveals", "revealed", "confirm", "confirms", "confirmed", "establish", "establishes",
           "established", "prove", "proves", "proved", "outperform", "outperforms", "outperformed",
           "superior", "better than", "as good as", "equivalent to", "clearly", "definitively",
           "always", "never", "robustly", "conclusively", "guarantee", "guarantees")
AMBANG_MIRIP = 0.6


def menguat(baris_lama, baris_baru):
    """Records {line, old, new, dropped, added} for each aligned pair whose claim got stronger."""
    pasangan = selaraskan(kalimat(baris_lama), kalimat(baris_baru))
    return [catatan_penguatan(lama, baru) for lama, baru in pasangan
            if kekuatan(baru.text) > kekuatan(lama.text)]


def kalimat(baris):
    badan = [b._replace(text="") if b.is_table else b for b in body_lines(baris)]
    return split_sentences(badan)


def selaraskan(lama, baru):
    """Pairs of (old, new) sentences that a revision rewrote rather than replaced."""
    pasangan = []
    pencocok = difflib.SequenceMatcher(None, [k.text for k in lama], [k.text for k in baru],
                                       autojunk=False)
    for op, i1, i2, j1, j2 in pencocok.get_opcodes():
        if op == "replace":
            pasangan += [(a, b) for a, b in zip(lama[i1:i2], baru[j1:j2]) if mirip(a.text, b.text)]
    return pasangan


def mirip(lama, baru):
    kemiripan = difflib.SequenceMatcher(None, lama.split(), baru.split(), autojunk=False).ratio()
    return kemiripan >= AMBANG_MIRIP


def kekuatan(teks):
    return len(istilah(teks, PENGUAT)) - len(istilah(teks, RAGU))


def istilah(teks, leksikon):
    return set(hitung_istilah(teks, leksikon))


def hitung_istilah(teks, leksikon):
    """{term: occurrences} of each lexicon term found in `teks`; istilah() is its key set."""
    kecil = teks.lower()
    jumlah = {t: len(re.findall(rf"\b{re.escape(t)}\b", kecil)) for t in leksikon}
    return {t: kali for t, kali in jumlah.items() if kali}


def catatan_penguatan(lama, baru):
    return {"line": baru.line, "old": lama.text, "new": baru.text,
            "dropped": sorted(istilah(lama.text, RAGU) - istilah(baru.text, RAGU)),
            "added": sorted(istilah(baru.text, PENGUAT) - istilah(lama.text, PENGUAT))}


def bagian_klaim(pasangan):
    return ([f"## Claims made stronger ({len(pasangan)})", "",
             "Restore the earlier wording, or record in the revision notes why the evidence now "
             "supports the stronger claim.", ""]
            + [f"- L{p['line']}: \"{p['old']}\" -> \"{p['new']}\" (dropped: "
               f"{', '.join(p['dropped']) or 'none'}; added: {', '.join(p['added']) or 'none'})"
               for p in pasangan])
