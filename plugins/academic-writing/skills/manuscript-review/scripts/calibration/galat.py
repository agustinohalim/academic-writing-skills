"""Why a calibration run stops. plant_defects.py and score_planted.py turn each into one stderr line
and exit status 2 in their main; the message is that line.
"""


class GalatKalibrasi(Exception):
    pass


class NaskahTakTerbaca(GalatKalibrasi):
    def __init__(self, jalur, galat):
        super().__init__(f"{jalur}: cannot read the manuscript ({alasan(galat)})")


class TakTertanam(GalatKalibrasi):
    def __init__(self, tanpa_situs):
        super().__init__("no defect could be planted (no site for: "
                         f"{', '.join(tanpa_situs) or 'any type'})")


class KunciRusak(GalatKalibrasi):
    def __init__(self, berkas, sebab):
        super().__init__(f"{berkas}: not a readable key.json ({sebab})")


class KeluaranGagal(GalatKalibrasi):
    def __init__(self, galat):
        super().__init__(f"cannot write {galat.filename or 'the output'}: {alasan(galat)}")


def alasan(galat):
    return getattr(galat, "strerror", None) or str(galat)
