"""Whether a findings_final.json carries every field compare_panels.py reads: decision, ready, the
desk verdict, each dimension median, clusters with a severity, and roles_run when present. A
hand-edited or older file can lack one; muat_tinjauan() turns the first such field into
FinalTakLengkap.
"""

from numbers import Real

from review_schema import DIMENSIONS


def bidang_tak_terbaca(final):
    """The first field of `final` the comparison cannot read, or None."""
    syarat = [("decision", "decision" in final), ("ready", "ready" in final),
              ("desk_decision.verdict", vonis_terbaca(final.get("desk_decision"))),
              ("clusters", klaster_terbaca(final.get("clusters"))),
              ("roles_run", isinstance(final.get("roles_run") or [], list))]
    syarat += [(f"scores.{dimensi}.median", median_terbaca(final.get("scores"), dimensi))
               for dimensi in DIMENSIONS]
    return next((bidang for bidang, terbaca in syarat if not terbaca), None)


def vonis_terbaca(meja):
    return isinstance(meja, dict) and "verdict" in meja


def klaster_terbaca(klaster):
    return isinstance(klaster, list) and all(
        isinstance(k, dict) and isinstance(k.get("severity"), str) for k in klaster)


def median_terbaca(skor, dimensi):
    nilai = skor.get(dimensi) if isinstance(skor, dict) else None
    median = nilai.get("median") if isinstance(nilai, dict) else None
    return isinstance(median, Real) and not isinstance(median, bool)
