"""The two kinds of stability control and what each holds fixed: whether both workspaces froze the
same manuscript (equal sha256 in meta.json), which score dimensions count as science, and the
sentence the report uses to say so. A new kind is one new entry in JENIS.
"""

from typing import NamedTuple

from review_schema import DIMENSIONS


class Jenis(NamedTuple):
    nama: str
    naskah_sama: bool
    dimensi_sains: list
    dipegang: str


JENIS = {
    "repeat": Jenis("repeat", True, list(DIMENSIONS),
                    "the same frozen manuscript, reviewed by two independent panel runs"),
    "rewrite": Jenis("rewrite", False, [d for d in DIMENSIONS if d != "presentation"],
                     "the science, with the wording rewritten (presentation-only rewrite)"),
}
