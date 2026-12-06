"""Late-finding guard: issues a re-review raises on text the previous full panel already read.

A verified finding is late when (1) the previous workspace's findings_final.json lists every
FULL_PANEL role in roles_run, (2) its quote, normalised by verify_quotes.normal(), occurs in the
previous frozen manuscript.md joined into one string, and (3) no cluster of the previous
findings_final.json is the same issue by issue_matching.sama(). A cluster is late when every member
is late. Policy decided by the author: a late cluster still counts toward the decision and readiness
when it is critical; late major and minor clusters do not.

The previous workspace travels in <new>/previous.json ({"workspace": "<absolute path>"}): written by
impact_review.py (catat_ruang_lama), read back by consolidate_review.py (ruang_lama) when
--previous is not given. This module is the only place that knows that file. bagian_isu_lama()
is the impact.md section listing the earlier issues every role re-checks first.

A previous workspace, its findings_final.json or manuscript.md, or previous.json that cannot be
read raises RuangKerjaLamaTakTerbaca carrying the path; the caller decides what that costs.
"""

import json
import os

from decision_rules import FULL_PANEL
from issue_matching import sama
from review_schema import BERKAS_FINAL
from verify_quotes import normal

BERKAS_RUANG_LAMA = "previous.json"
PENGANTAR_ISU_LAMA = ("These are the criteria fixed before the revision was read: roles check "
                      "each one first, and a new issue on text the earlier panel already read is "
                      "reported as late.")


class RuangKerjaLamaTakTerbaca(Exception):
    def __init__(self, jalur):
        super().__init__(f"previous workspace {jalur}: not readable")
        self.jalur = jalur


def ruang_lama(ws, jalur_diberikan):
    if jalur_diberikan:
        return jalur_diberikan
    berkas = os.path.join(ws, BERKAS_RUANG_LAMA)
    if not os.path.exists(berkas):
        return None
    jalur = json_lama(berkas, berkas).get("workspace")
    if not isinstance(jalur, str):
        raise RuangKerjaLamaTakTerbaca(berkas)
    return jalur


def catat_ruang_lama(baru, lama):
    with open(os.path.join(baru, BERKAS_RUANG_LAMA), "w", encoding="utf-8") as f:
        json.dump({"workspace": os.path.abspath(lama)}, f, ensure_ascii=False, indent=1)


def terlambat(temuan, jalur_lama):
    final, naskah = muat_lama(jalur_lama)
    if not set(FULL_PANEL) <= set(final.get("roles_run") or ()):
        return set()
    klaster_lama = final.get("clusters") or []
    return {t["uid"] for t in temuan
            if normal(t["quote"]) in naskah and not any(sama(c, t) for c in klaster_lama)}


def muat_lama(jalur_lama):
    """Returns (previous findings_final.json, previous manuscript joined and normalised)."""
    final = json_lama(os.path.join(jalur_lama, BERKAS_FINAL), jalur_lama)
    try:
        with open(os.path.join(jalur_lama, "manuscript.md"), encoding="utf-8") as f:
            naskah = normal(" ".join(f.read().splitlines()))
    except (OSError, UnicodeDecodeError) as e:
        raise RuangKerjaLamaTakTerbaca(jalur_lama) from e
    return final, naskah


def json_lama(berkas, jalur):
    """The JSON object in one file the guard reads; any failure names jalur."""
    try:
        with open(berkas, encoding="utf-8") as f:
            isi = json.load(f)
    except (OSError, ValueError) as e:
        raise RuangKerjaLamaTakTerbaca(jalur) from e
    if not isinstance(isi, dict):
        raise RuangKerjaLamaTakTerbaca(jalur)
    return isi


def tandai_klaster(kl, uid_terlambat):
    for c in kl:
        c["late"] = bool(c["members"]) and all(u in uid_terlambat for u in c["members"])


def terhitung(klaster):
    return not klaster.get("late") or klaster["severity"] == "critical"


def bagian_isu_lama(ws_lama):
    berkas = os.path.join(ws_lama, BERKAS_FINAL)
    if not os.path.exists(berkas):
        return []
    isu = [c for c in json_lama(berkas, ws_lama).get("clusters") or [] if c["severity"] != "minor"]
    return ([f"## Earlier issues to re-check first ({len(isu)})", "", PENGANTAR_ISU_LAMA, ""]
            + [f"- [{c['severity']}] {c['title']} (roles: {', '.join(c['roles'])})" for c in isu]
            + [""])
