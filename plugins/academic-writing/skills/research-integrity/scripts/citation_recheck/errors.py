"""Failures of the citation recheck. RecheckInputError: a manuscript or output the user named
cannot be used, or a manuscript has no reference-list heading (changed_citations.py exits 2)."""


class RecheckInputError(Exception):
    pass
