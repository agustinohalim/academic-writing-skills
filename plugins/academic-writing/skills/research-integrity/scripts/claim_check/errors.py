"""Failures of the claim-to-source check. ClaimInputError: a file or folder the user named cannot
be used (check_claims.py exits 2). PdfTextUnavailable: one PDF yields no text, so that source is
marked not_readable and the run goes on."""


class ClaimInputError(Exception):
    pass


class PdfTextUnavailable(Exception):
    pass
