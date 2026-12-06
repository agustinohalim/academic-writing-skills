"""The numbers of a manuscript that no results value matches, each with its line, section,
context (at most 80 characters around it), and weight. A manuscript that cannot be read raises
NumberInputError."""

from typing import NamedTuple

from manuscript_body import BodyLine, body_lines

from .errors import read_text
from .manuscript_numbers import PrintedNumber, printed_numbers
from .result_values import ResultValues
from .section_weight import sections_by_line, weight
from .source_match import is_sourced

CONTEXT_WIDTH = 80


class Finding(NamedTuple):
    line: int
    section: str
    token: str
    context: str
    weight: str


class ManuscriptCheck(NamedTuple):
    checked: int
    findings: list[Finding]


def find_unsourced(manuscript: str, values: ResultValues, min_integer: int) -> ManuscriptCheck:
    raw_lines = read_text(manuscript).splitlines()
    body = body_lines(raw_lines)
    printed = printed_numbers(raw_lines, body, min_integer)
    lines_by_number = {line.number: line for line in body}
    sections = sections_by_line(raw_lines)
    findings = [_finding(lines_by_number[number.line], number, sections[number.line])
                for number in printed if not is_sourced(number, values)]
    return ManuscriptCheck(len(printed), findings)


def _finding(line: BodyLine, number: PrintedNumber, section: str) -> Finding:
    return Finding(number.line, section, number.token, _context(line.text, number),
                   weight(line, section))


def _context(text: str, number: PrintedNumber) -> str:
    start = max(0, number.start - (CONTEXT_WIDTH - len(number.token)) // 2)
    return " ".join(text[start:start + CONTEXT_WIDTH].split())
