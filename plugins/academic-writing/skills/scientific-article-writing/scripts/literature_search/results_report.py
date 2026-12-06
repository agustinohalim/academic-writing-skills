"""Markdown output of search_literature.py: the results table, and the search-log row that the gap
record cites as "the search"."""

import os

import verify_references

RESULTS_HEADER = ("| # | Year | First author | Title | Venue | Cited by | DOI | In library | Retracted |\n"
                  "|---|---|---|---|---|---|---|---|---|")
LOG_HEADER = ("| Date | Database | Command and query | Filters | Hits | Returned | In library |\n"
              "|---|---|---|---|---|---|---|")
LOG_FIELDS = ("date", "database", "command", "filters", "hits", "returned", "in_library")


def results_table(rows):
    lines = [RESULTS_HEADER] + [result_line(number, row) for number, row in enumerate(rows, 1)]
    return "\n".join(lines) + "\n"


def result_line(number, row):
    return table_line([number, row["year"], row["first_author"], row["title"], row["venue"],
                       row["cited_by"], row["doi"], yes_or_blank(row.get("in_library")),
                       yes_or_blank(row["retracted"])])


def yes_or_blank(flag):
    return "yes" if flag else ""


def append_log(path, entry):
    is_new_log = not os.path.isfile(path) or os.path.getsize(path) == 0
    with open(path, "a", encoding="utf-8") as log_file:
        if is_new_log:
            log_file.write(LOG_HEADER + "\n")
        log_file.write(table_line([entry[field] for field in LOG_FIELDS]) + "\n")


def table_line(values):
    cells = ["" if value is None else verify_references.cell(str(value)) for value in values]
    return "| " + " | ".join(cells) + " |"
