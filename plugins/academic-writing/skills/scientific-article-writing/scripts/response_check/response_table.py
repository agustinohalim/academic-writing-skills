"""Response-letter tables: every Markdown table whose header names a comment, a response, and a
change/location column (optional id column), with the "Reviewer N" / "Penelaah N" / "Reviewer A" /
"Editor" heading above it as the reviewer label ("table N" when there is none). One ResponseRow per
comment; its change is None only for a comment block with no change label (response_blocks)."""

import re
from typing import NamedTuple

COLUMN_NAMES = {
    "comment": frozenset({"comment", "reviewer comment", "concern", "point", "komentar",
                          "komentar penelaah"}),
    "response": frozenset({"response", "reply", "our response", "author response", "tanggapan",
                           "jawaban"}),
    "change": frozenset({"change", "changes", "revision", "location", "where", "change made",
                         "perubahan", "lokasi"}),
    "id": frozenset({"#", "no", "id", "nomor"}),
}
REQUIRED_ROLES = ("comment", "response", "change")
EXPECTED_HEADERS = ("a Markdown table with a comment column (comment, reviewer comment, concern, "
                    "point, komentar), a response column (response, reply, our response, tanggapan, "
                    "jawaban) and a change column (change, revision, location, where, perubahan, "
                    "lokasi)")
REVIEWER_HEADING = re.compile(r"^#{1,6}\s+.*?\b((?:reviewer|penelaah)\s*#?\s*(?:\d+|(?-i:[A-Z])\b)"
                              r"|editor\s*$)", re.IGNORECASE)
CELL_SEPARATOR = re.compile(r"(?<!\\)\|")
DIVIDER_CELL = re.compile(r"^:?-+:?$")


class ResponseRow(NamedTuple):
    reviewer: str
    number: int
    comment_id: str | None
    comment: str
    response: str
    change: str | None


def parse_response_tables(lines: list[str]) -> list[ResponseRow]:
    rows = []
    for table_number, (reviewer, table_lines) in enumerate(table_blocks(lines), 1):
        roles = column_roles(table_cells(table_lines[0]))
        if roles is not None:
            rows += table_rows(reviewer or f"table {table_number}", table_lines[1:], roles)
    return rows


def table_blocks(lines: list[str]) -> list[tuple[str, list[str]]]:
    blocks, reviewer, current_table = [], "", None
    for line in lines:
        reviewer = reviewer_label(line) or reviewer
        if not line.lstrip().startswith("|"):
            current_table = None
            continue
        if current_table is None:
            current_table = []
            blocks.append((reviewer, current_table))
        current_table.append(line)
    return blocks


def reviewer_label(line: str) -> str | None:
    heading = REVIEWER_HEADING.match(line)
    return " ".join(heading.group(1).split()) if heading else None


def column_roles(header_cells: list[str]) -> dict[str, int] | None:
    roles = {}
    for index, cell in enumerate(header_cells):
        name = " ".join(cell.replace("*", "").strip(" :").lower().split())
        role = next((role for role, names in COLUMN_NAMES.items() if name in names), None)
        if role is not None:
            roles.setdefault(role, index)
    return roles if all(role in roles for role in REQUIRED_ROLES) else None


def table_cells(line: str) -> list[str]:
    inner = line.strip().removeprefix("|").removesuffix("|")
    return [cell.strip() for cell in CELL_SEPARATOR.split(inner)]


def table_rows(reviewer: str, table_lines: list[str], roles: dict[str, int]) -> list[ResponseRow]:
    body = [cells for cells in map(table_cells, table_lines)
            if not all(DIVIDER_CELL.match(cell) for cell in cells)]
    rows = []
    for number, cells in enumerate(body, 1):
        cell = {role: cells[index] if index < len(cells) else "" for role, index in roles.items()}
        rows.append(ResponseRow(reviewer, number, cell.get("id") or None, cell["comment"],
                                cell["response"], cell["change"]))
    return rows
