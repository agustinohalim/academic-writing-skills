"""Reads the screeners' and the adjudicator's CSV files into {id: decision}, with decisions
normalised to include, exclude or maybe, and holds the one rule that maybe counts as include. A
file that cannot be read, has another header, repeats an id, or holds a row without an id or with an
unknown decision raises ScreeningInputError naming the file and line (header = line 1). The optional
reason column of a screener file is read separately, {id: reason}, for the recheck sample, by the
same id-to-text reader that reads the seed file's note column; both readers share the decision
reader's checks for unreadable files, missing ids, and repeated ids."""

import csv

from .errors import ScreeningInputError

ALIASES = {"include": "include", "yes": "include", "exclude": "exclude", "no": "exclude",
           "maybe": "maybe"}
SCREENER_HEADERS = (["id", "decision"], ["id", "decision", "reason"])
ADJUDICATOR_HEADERS = (["id", "decision"],)
REASON_COLUMN = 2


def read_decisions(path):
    return values_by_id(path, SCREENER_HEADERS, normalize_decision)


def read_adjudicated(path):
    return values_by_id(path, ADJUDICATOR_HEADERS, normalize_decision)


def read_reasons(path):
    return text_column_by_id(path, SCREENER_HEADERS, REASON_COLUMN)


def text_column_by_id(path, allowed_headers, column):
    return values_by_id(path, allowed_headers,
                        lambda row, _where: row[column].strip() if len(row) > column else "")


def values_by_id(path, allowed_headers, value_of):
    try:
        with open(path, encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.reader(csv_file)
            check_header(path, next(reader, None), allowed_headers)
            return collect_by_id(path, reader, value_of)
    except (OSError, ValueError, csv.Error) as error:
        raise ScreeningInputError(f"cannot read {path}: {error}") from error


def check_header(path, header, allowed_headers):
    columns = [name.strip().lower() for name in header or []]
    if columns not in allowed_headers:
        expected = " or ".join(",".join(allowed) for allowed in allowed_headers)
        raise ScreeningInputError(f"{path}, line 1: header {','.join(columns) or '(empty)'}, "
                                  f"expected {expected}")


def collect_by_id(path, reader, value_of):
    values = {}
    for row in reader:
        if not any(cell.strip() for cell in row):
            continue
        where = f"{path}, line {reader.line_num}"
        record_id = row_id(row, where)
        if record_id in values:
            raise ScreeningInputError(f"{where}: id {record_id} appears twice in one file")
        values[record_id] = value_of(row, where)
    return values


def row_id(row, where):
    record_id = row[0].strip()
    if not record_id:
        raise ScreeningInputError(f"{where}: the row has no id")
    return record_id


def normalize_decision(row, where):
    value = row[1] if len(row) > 1 else ""
    decision = ALIASES.get(value.strip().lower())
    if decision is None:
        raise ScreeningInputError(f"{where}: unknown decision {value!r}; use include, exclude, maybe, "
                                  f"yes or no")
    return decision


def binary_decision(decision):
    return "include" if decision == "maybe" else decision
