"""The revision a response letter points at: old and new manuscript lines, the new-file lines that
changed (difflib replace/insert opcodes, 1-based), and the heading sections of new.md with their
line spans. A section runs from its heading to the line before the next heading of the same or a
higher level; its title is the heading text without a leading number such as 3.2."""

import difflib
import re
from typing import NamedTuple

import verify_references as vr

CHANGING_OPCODES = ("replace", "insert")
HEADING_NUMBER = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+")


class Section(NamedTuple):
    title: str
    number: str | None
    start: int
    end: int


class Revision(NamedTuple):
    old_lines: list[str]
    new_lines: list[str]
    changed: frozenset[int]
    sections: list[Section]


def build_revision(old_lines: list[str], new_lines: list[str]) -> Revision:
    return Revision(old_lines, new_lines, changed_lines(old_lines, new_lines),
                    section_spans(new_lines))


def changed_lines(old_lines: list[str], new_lines: list[str]) -> frozenset[int]:
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False)
    return frozenset(line for tag, _, _, new_start, new_end in matcher.get_opcodes()
                     if tag in CHANGING_OPCODES for line in range(new_start + 1, new_end + 1))


def section_spans(lines: list[str]) -> list[Section]:
    headings = [(number, len(match.group(1)), match.group(2).strip())
                for number, match in enumerate(map(vr.MD_HEADING.match, lines), 1) if match]
    sections = []
    for index, (start, level, text) in enumerate(headings):
        following = (later_start for later_start, later_level, _ in headings[index + 1:]
                     if later_level <= level)
        end = next(following, len(lines) + 1) - 1
        number = heading_number(text)
        sections.append(Section(HEADING_NUMBER.sub("", text), number, start, end))
    return sections


def heading_number(title: str) -> str | None:
    match = HEADING_NUMBER.match(title)
    return match.group(1) if match else None
