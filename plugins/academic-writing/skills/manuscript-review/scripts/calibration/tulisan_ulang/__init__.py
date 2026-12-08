"""Whether a rewrite of a manuscript changed only its presentation, behind check_rewrite.py.

Both versions are read on the body before the reference list. Heavy checks: printed numbers,
citations, reference entries, table rows, headings, and the counts of hedges and boosters must be
the same. Light findings: a body length that moved by more than 15%, and a rewrite too close to the
original to test anything.
"""

from .laporan import json_tulisan, laporan_tulisan
from .periksa import HasilTulisan, periksa_tulisan

__all__ = ["HasilTulisan", "json_tulisan", "laporan_tulisan", "periksa_tulisan"]
