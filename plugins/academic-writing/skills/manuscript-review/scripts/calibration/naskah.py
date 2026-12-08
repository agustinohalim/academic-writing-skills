"""Reading a manuscript the calibration CLIs work on: plant_defects.py reads the finished manuscript,
check_rewrite.py the original and its rewrite. An unreadable file raises NaskahTakTerbaca.
"""

from .galat import NaskahTakTerbaca


def baca_naskah(jalur):
    try:
        with open(jalur, encoding="utf-8") as f:
            return f.read().splitlines()
    except (OSError, UnicodeDecodeError) as e:
        raise NaskahTakTerbaca(jalur, e) from e
