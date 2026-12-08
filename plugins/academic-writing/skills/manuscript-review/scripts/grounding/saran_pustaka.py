"""The literature suggestions of a consolidated panel: for each counted cluster
(late_findings.terhitung), the "literature_query" of the cluster itself or, when absent, of the
first member finding that has one (members matched by uid). Clusters without a query give no
suggestion. Reads nothing from disk: check_literature_leads.py hands in the clusters of
findings_final.json and the panel's findings.
"""

from typing import NamedTuple

from late_findings import terhitung
from review_schema import kueri_sah


class Saran(NamedTuple):
    klaster: str
    judul: str
    peran: list
    baris: int | None
    kueri: str


class HasilSaran(NamedTuple):
    saran: Saran
    jumlah: int
    hasil: list


def kumpulkan_saran(kl, temuan):
    """One Saran per counted cluster with a literature query, in cluster order."""
    temuan_per_uid = {t["uid"]: t for t in temuan}
    berkueri = ((c, kueri_klaster(c, temuan_per_uid)) for c in kl if terhitung(c))
    return [Saran(klaster=c["uid"], judul=c["title"], peran=c["roles"], baris=c["line"],
                  kueri=kueri) for c, kueri in berkueri if kueri]


def kueri_klaster(klaster, temuan_per_uid):
    """The cluster's own literature_query, else the first member's, else None."""
    calon = [klaster] + [temuan_per_uid.get(uid, {}) for uid in klaster.get("members") or []]
    return next((t["literature_query"] for t in calon if kueri_sah(t.get("literature_query"))),
                None)
