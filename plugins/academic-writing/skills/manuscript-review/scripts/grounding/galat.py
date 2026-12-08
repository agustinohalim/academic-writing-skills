"""Why check_literature_leads.py stops without a report. Its main turns each into one stderr line
and exit status 2; the message is that line.
"""


class GalatPustaka(Exception):
    pass


class PemakaianSalah(GalatPustaka):
    def __init__(self, pesan):
        super().__init__(f"usage error: {pesan}")


class KeluaranGagal(GalatPustaka):
    def __init__(self, galat, tersisa):
        sisa = f"; could not remove {', '.join(tersisa)}" if tersisa else ""
        super().__init__(f"cannot write {galat.filename or 'the output'}: "
                         f"{galat.strerror or galat}{sisa}")
