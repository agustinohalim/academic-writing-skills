"""key.json: which defects were planted where. Written beside the planted copy, read back by the
scorer, and never placed where the panel works: a folder that already holds a key, or that is
(or lies inside) a review workspace, is refused. A review workspace is recognised by the
sections.json and findings/ that prepare_review.py creates in it.
"""

import json
import os

from .galat import KunciRusak

BERKAS_KUNCI = "key.json"
PENANDA_RUANG_KERJA = ("sections.json", "findings")
KOLOM_CACAT = {"id": str, "type": str, "section": (str, type(None)), "line": int, "before": str,
               "after": str}


def folder_terlarang(folder):
    """Why `folder` may not receive a key, or None when it may."""
    if os.path.exists(os.path.join(folder, BERKAS_KUNCI)):
        return f"{folder} already holds {BERKAS_KUNCI}; choose a new folder"
    ruang = next((jalur for jalur in leluhur(folder) if ruang_kerja(jalur)), None)
    if ruang:
        return (f"{folder} is inside the review workspace {ruang}; "
                "keep the key out of the panel's reach")
    return None


def leluhur(folder):
    jalur = os.path.abspath(folder)
    while True:
        yield jalur
        induk = os.path.dirname(jalur)
        if induk == jalur:
            return
        jalur = induk


def ruang_kerja(jalur):
    return all(os.path.exists(os.path.join(jalur, penanda)) for penanda in PENANDA_RUANG_KERJA)


def susun_kunci(sumber, seed, hasil):
    urut = sorted(hasil.tanaman, key=lambda pasangan: pasangan[1].no)
    return {"source": os.path.abspath(sumber), "seed": seed,
            "defects": [{"id": f"D{nomor}", "type": jenis, "line": tanaman.no,
                         "section": tanaman.seksi, "before": tanaman.sebelum,
                         "after": tanaman.sesudah}
                        for nomor, (jenis, tanaman) in enumerate(urut, 1)]}


def tulis_kunci(folder, kunci):
    with open(os.path.join(folder, BERKAS_KUNCI), "w", encoding="utf-8") as f:
        json.dump(kunci, f, ensure_ascii=False, indent=1)


def baca_kunci(berkas):
    """The key in `berkas`; raises KunciRusak when it cannot be read or lacks a field scoring uses."""
    try:
        with open(berkas, encoding="utf-8") as f:
            kunci = json.load(f)
    except (OSError, ValueError) as e:
        raise KunciRusak(berkas, e) from e
    if not kunci_utuh(kunci):
        raise KunciRusak(berkas, "expected source, seed and defects, each defect with "
                                 f"{', '.join(KOLOM_CACAT)}")
    return kunci


def kunci_utuh(kunci):
    return (isinstance(kunci, dict) and {"source", "seed"} <= set(kunci)
            and isinstance(kunci.get("defects"), list) and all(map(cacat_utuh, kunci["defects"])))


def cacat_utuh(cacat):
    return isinstance(cacat, dict) and all(
        kolom in cacat and isinstance(cacat[kolom], jenis) for kolom, jenis in KOLOM_CACAT.items())
