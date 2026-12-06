"""Reads the screeners' and the adjudicator's CSV files into {id: decision}, with decisions
normalised to include, exclude or maybe, and holds the one rule that maybe counts as include. A
file that cannot be read, has another header, repeats an id, or holds a row without an id or with an
unknown decision raises ScreeningInputError naming the file and line (header = line 1)."""

import csv

from .errors import ScreeningInputError

ALIASES = {"include": "include", "yes": "include", "exclude": "exclude", "no": "exclude",
           "maybe": "maybe"}
SCREENER_HEADERS = (["id", "decision"], ["id", "decision", "reason"])
ADJUDICATOR_HEADERS = (["id", "decision"],)


def read_decisions(path):
    return decisions_by_id(path, SCREENER_HEADERS)


def read_adjudicated(path):
    return decisions_by_id(path, ADJUDICATOR_HEADERS)


def decisions_by_id(path, allowed_headers):
    try:
        with open(path, encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.reader(csv_file)
            check_header(path, next(reader, None), allowed_headers)
            return collect_decisions(path, reader)
    except (OSError, ValueError, csv.Error) as error:
        raise ScreeningInputError(f"cannot read {path}: {error}") from error


def check_header(path, header, allowed_headers):
    columns = [name.strip().lower() for name in header or []]
    if columns not in allowed_headers:
        expected = " or ".join(",".join(allowed) for allowed in allowed_headers)
        raise ScreeningInputError(f"{path}, line 1: header {','.join(columns) or '(empty)'}, "
                                  f"expected {expected}")


def collect_decisions(path, reader):
    decisions = {}
    for row in reader:
        if not any(cell.strip() for cell in row):
            continue
        where = f"{path}, line {reader.line_num}"
        record_id, decision = row_fields(row, where)
        if record_id in decisions:
            raise ScreeningInputError(f"{where}: id {record_id} appears twice in one file")
        decisions[record_id] = normalize_decision(decision, where)
    return decisions


def row_fields(row, where):
    record_id, decision = (row + ["", ""])[:2]
    if not record_id.strip():
        raise ScreeningInputError(f"{where}: the row has no id")
    return record_id.strip(), decision


def normalize_decision(value, where):
    decision = ALIASES.get(value.strip().lower())
    if decision is None:
        raise ScreeningInputError(f"{where}: unknown decision {value!r}; use include, exclude, maybe, "
                                  f"yes or no")
    return decision


def binary_decision(decision):
    return "include" if decision == "maybe" else decision
