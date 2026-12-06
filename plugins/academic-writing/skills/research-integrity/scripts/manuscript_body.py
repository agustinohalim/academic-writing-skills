"""Body lines of a Markdown manuscript: what the checks read, without the reference list,
blockquotes (`>`), headings, or HTML comments (which may span lines).

Shared by check_claims.py (claim_check/), recheck_statistics.py (statistics_recheck/),
check_numbers.py (number_provenance/), and changed_citations.py (citation_recheck/). The
reference list starts at the same heading verify_references.find_section recognises, so the
body here and the entries from verify_references.load_entries never overlap. body_paragraphs
groups consecutive non-blank body lines.
"""

import re
from typing import NamedTuple

import verify_references as vr

COMMENT_OPEN, COMMENT_CLOSE = "<!--", "-->"
SHORT_HEADING = 40


class BodyLine(NamedTuple):
    number: int
    text: str
    in_abstract: bool
    is_table: bool


def body_lines(lines: list[str]) -> list[BodyLine]:
    body = []
    in_comment, abstract_level = False, None
    for number, line in enumerate(lines[:_reference_start(lines)], 1):
        visible, in_comment = _visible_text(line, in_comment)
        heading = vr.MD_HEADING.match(visible.strip())
        if heading:
            abstract_level = _abstract_level(heading, abstract_level)
        text = "" if heading or visible.lstrip().startswith(">") else visible.rstrip()
        is_table = text.lstrip().startswith("|")
        body.append(BodyLine(number, text, abstract_level is not None, is_table))
    return body


def body_paragraphs(body: list[BodyLine]) -> list[list[BodyLine]]:
    paragraphs, current = [], []
    for line in body:
        if line.text.strip():
            current.append(line)
        elif current:
            paragraphs.append(current)
            current = []
    return paragraphs + [current] if current else paragraphs


def _reference_start(lines: list[str]) -> int:
    start = len(lines)
    for index, line in enumerate(lines):
        candidate = vr.heading_text(line)
        is_heading = vr.MD_HEADING.match(line.strip()) or len(line.strip()) < SHORT_HEADING
        if candidate and vr.REF_HEADING.match(candidate) and is_heading:
            start = index
    return start


def _visible_text(line: str, in_comment: bool) -> tuple[str, bool]:
    visible, position = [], 0
    while position < len(line):
        marker = COMMENT_CLOSE if in_comment else COMMENT_OPEN
        found = line.find(marker, position)
        if found < 0:
            visible.append("" if in_comment else line[position:])
            break
        visible.append("" if in_comment else line[position:found])
        position, in_comment = found + len(marker), not in_comment
    return "".join(visible), in_comment


def _abstract_level(heading: re.Match[str], abstract_level: int | None) -> int | None:
    level = len(heading.group(1))
    if abstract_level is not None and level <= abstract_level:
        abstract_level = None
    if "abstract" in vr.heading_text(heading.group(0)).lower():
        return level
    return abstract_level
