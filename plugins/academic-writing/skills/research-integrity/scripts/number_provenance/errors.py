"""Failures of the number-provenance check. NumberInputError: a manuscript, results file, or
output the user named cannot be used (check_numbers.py exits 2). read_text is the one place a
named input file is opened, so an unreadable manuscript and an unreadable results file fail the
same way."""


class NumberInputError(Exception):
    pass


def read_text(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError as error:
        raise NumberInputError(f"cannot read {path}: {error}") from error
