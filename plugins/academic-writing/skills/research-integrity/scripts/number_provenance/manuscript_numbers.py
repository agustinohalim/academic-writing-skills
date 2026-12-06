"""Numbers a manuscript prints that need a source: decimals and integers with optional sign,
thousands separators, and percent, read from the body after excluded_spans. Standalone years
1900-2099 and integers up to min_integer are skipped (a percentage is never skipped), and so is
every paragraph that contains the marker <!-- numbers: ignore --> or whose nearest non-blank
line before it does; the marker is read from the raw lines because body_lines strips HTML
comments."""

import re
from typing import NamedTuple

from manuscript_body import BodyLine, body_paragraphs
from statistics_recheck import parse_number

from .excluded_spans import blank_excluded

IGNORE_MARKER = "<!-- numbers: ignore -->"
PRINTED_NUMBER = re.compile(
    r"(?<![\w.,%])[-−–]?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)(?:\s?%)?"
    r"(?!\w|[.,]\d)")
FIRST_YEAR, LAST_YEAR = 1900, 2099


class PrintedNumber(NamedTuple):
    line: int
    token: str
    start: int
    value: float
    is_percent: bool


def printed_numbers(raw_lines: list[str], body: list[BodyLine],
                    min_integer: int) -> list[PrintedNumber]:
    ignored = _ignored_lines(raw_lines, body)
    return [number for line in body if line.text and line.number not in ignored
            for number in _line_numbers(line, min_integer)]


def _ignored_lines(raw_lines: list[str], body: list[BodyLine]) -> set[int]:
    return {line.number for paragraph in body_paragraphs(body)
            if _is_ignored(raw_lines, paragraph) for line in paragraph}


def _is_ignored(raw_lines: list[str], paragraph: list[BodyLine]) -> bool:
    before = [raw for raw in raw_lines[:paragraph[0].number - 1] if raw.strip()]
    own = [raw_lines[line.number - 1] for line in paragraph]
    return any(IGNORE_MARKER in raw for raw in own + before[-1:])


def _line_numbers(line: BodyLine, min_integer: int) -> list[PrintedNumber]:
    found = [_printed(line.number, match)
             for match in PRINTED_NUMBER.finditer(blank_excluded(line.text))]
    return [number for number in found if _needs_source(number, min_integer)]


def _printed(line_number: int, match: re.Match[str]) -> PrintedNumber:
    token = match.group(0)
    return PrintedNumber(line_number, token, match.start(), parse_number(plain_digits(token)),
                         token.endswith("%"))


def _needs_source(number: PrintedNumber, min_integer: int) -> bool:
    if number.is_percent or "." in number.token:
        return True
    is_year = number.token.isdigit() and FIRST_YEAR <= number.value <= LAST_YEAR
    return not is_year and abs(number.value) > min_integer


def plain_digits(token: str) -> str:
    return token.rstrip("%").strip().replace(",", "")
