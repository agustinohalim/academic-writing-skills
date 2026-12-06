"""The defect catalogue plant_defects.py draws from.

Each module is one defect type and exposes tanam(peta, rng) -> Tanaman, or None when the manuscript
has no suitable site. KATALOG maps the type name used on the command line and in key.json to that
function, in the fixed order the seeded shuffle starts from. A new type is one new module and one
entry here.
"""

from . import (direction_flip, leakage, number_mismatch, overclaim, p_value_inconsistent,
               sample_size_mismatch, unsupported_generalisation)
from .peta_naskah import PetaNaskah, petakan, tandai
from .tanaman import Tanaman

KATALOG = {
    "number_mismatch": number_mismatch.tanam,
    "direction_flip": direction_flip.tanam,
    "overclaim": overclaim.tanam,
    "leakage": leakage.tanam,
    "unsupported_generalisation": unsupported_generalisation.tanam,
    "sample_size_mismatch": sample_size_mismatch.tanam,
    "p_value_inconsistent": p_value_inconsistent.tanam,
}

__all__ = ["KATALOG", "PetaNaskah", "Tanaman", "petakan", "tandai"]
