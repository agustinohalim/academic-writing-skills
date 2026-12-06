"""Values a revision changed: swapped in place yet still present elsewhere, removed, or new.

A value is a number with a decimal point or %, an integer of two or more digits other than a
year, or an acronym-like term such as OLS, AUROC, XGBoost. Lines after the reference list are not
claims; their numbers (volumes, pages) are noise, so counting stops at batas_badan(). A rewritten
paragraph drops and adds many terms; only a short in-place swap ("81%" -> "78%", "OLS" -> "SEM")
says the quantity or the method itself changed, so only those make a value stale when it still
appears elsewhere. impact_review.py renders the sections below into impact.md.
"""

import difflib
import re
from collections import Counter
from typing import NamedTuple

ANGKA = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*%?(?![\w])")
ISTILAH = re.compile(r"\b[A-Za-z0-9-]*[A-Z][A-Za-z0-9-]*[A-Z][A-Za-z0-9-]*\b")
AKHIR = re.compile(r"^#+\s*(references|daftar pustaka|bibliography|acknowledg|ucapan terima kasih)",
                   re.I)
GANTI_PENDEK = 3


class PerubahanNilai(NamedTuple):
    sebelum: Counter
    sesudah: Counter
    basi: list


def bandingkan_nilai(lama, baru, langkah):
    """`langkah` are the line-level difflib opcodes from `lama` to `baru`."""
    batas_lama = batas_badan(lama)
    diganti = set()
    for op, i1, i2, j1, j2 in langkah:
        if op == "replace" and i1 < batas_lama:
            diganti |= substitusi(" ".join(lama[i1:i2]), " ".join(baru[j1:j2]))
    sebelum, sesudah = hitung(lama), hitung(baru)
    basi = sorted(t for t in diganti if 0 < sesudah[t] < sebelum[t])
    return PerubahanNilai(sebelum, sesudah, basi)


def batas_badan(baris):
    for no, b in enumerate(baris):
        if AKHIR.match(b):
            return no
    return len(baris)


def hitung(baris):
    c = Counter()
    for b in baris[:batas_badan(baris)]:
        c.update(nilai(b))
    return c


def nilai(b):
    if b.startswith("#"):  # heading numbers ("## 2.1 …") are structure, not values
        b = re.sub(r"^#+\s*[\d.]*", "", b)
    hasil = []
    for m in ANGKA.findall(b):
        polos = m.rstrip("%")
        if "." in polos or "," in polos or m.endswith("%"):
            hasil.append(m)
        elif len(polos) >= 2 and not re.fullmatch(r"(19|20)\d\d", polos):
            hasil.append(m)
    hasil += [t for t in ISTILAH.findall(b) if sum(c.isupper() for c in t) >= 2 and not t.isdigit()]
    return hasil


def substitusi(a, b):
    """Values in `a` that a short in-place word swap replaced with another value in `b`."""
    wa, wb = a.split(), b.split()
    hasil = set()
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, wa, wb, autojunk=False).get_opcodes():
        if op == "replace" and i2 - i1 <= GANTI_PENDEK and j2 - j1 <= GANTI_PENDEK:
            lama, baru = set(nilai(" ".join(wa[i1:i2]))), set(nilai(" ".join(wb[j1:j2])))
            if lama and baru:
                hasil |= lama - baru
    return hasil


def mengandung(b, t):
    return re.search(r"(?<![\w.])" + re.escape(t) + r"(?![\w])", b) is not None


def bagian_basi(perubahan, lokasi):
    """`lokasi(value)` lists where the value still appears in the new version: "L<n> (section)"."""
    return ([f"## Changed in some places, still present in others ({len(perubahan.basi)})", "",
             "Each of these was swapped for another value in at least one place but still appears "
             "elsewhere. Check every remaining occurrence: a stale restatement, or a different "
             "quantity that happens to share the value?", ""]
            + [f"- `{t}` ({perubahan.sebelum[t]} -> {perubahan.sesudah[t]}): {', '.join(lokasi(t))}"
               for t in perubahan.basi])


def bagian_hilang_muncul(perubahan):
    hilang = sorted(t for t in perubahan.sebelum if perubahan.sesudah[t] == 0)
    muncul = sorted(t for t in perubahan.sesudah if perubahan.sebelum[t] == 0)
    L = []
    if hilang:
        L += ["", f"## Removed everywhere ({len(hilang)})", "", ", ".join(f"`{t}`" for t in hilang)]
    if muncul:
        L += ["", f"## New in this version ({len(muncul)})", "",
              ", ".join(f"`{t}`" for t in muncul)]
    return L
