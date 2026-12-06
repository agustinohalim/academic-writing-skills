"""One finding of the response-letter check: which reviewer and row, which check, heavy or light,
and the detail shown in the report."""

from typing import NamedTuple

from .response_table import ResponseRow

HEAVY, LIGHT = "heavy", "light"


class Finding(NamedTuple):
    reviewer: str
    row: str
    check: str
    weight: str
    detail: str


def row_finding(row: ResponseRow, check: str, weight: str, detail: str) -> Finding:
    return Finding(row.reviewer, str(row.number), check, weight, detail)
