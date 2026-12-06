"""Checks a row's quoted passages against the revision. A passage given as new text must be in
new.md and not already in old.md. A paragraph anchor (the quoted start of the paragraph that
changed) must be in new.md, and its paragraph, from that line to the next blank line, must hold a
changed line. Quotes compare after normalising whitespace, **, backticks, and quote marks
(straight, curly, single, and double all match each other)."""

from verify_quotes import normal

from .findings import HEAVY, Finding, row_finding
from .response_table import ResponseRow
from .revision import Revision

MIN_QUOTE_CHARS = 8
QUOTE_MARKS = str.maketrans({"“": "'", "”": "'", "‘": "'", "’": "'", '"': "'"})


def quote_findings(row: ResponseRow, quotes: list[str], revision: Revision) -> list[Finding]:
    new_text = comparable(" ".join(revision.new_lines))
    old_text = comparable(" ".join(revision.old_lines))
    findings = []
    for quote in (comparable(quote) for quote in quotes):
        if len(quote) < MIN_QUOTE_CHARS:
            continue
        if quote not in new_text:
            findings.append(row_finding(row, "quoted text", HEAVY,
                                        f'quoted text not in the revision: "{quote}"'))
        elif quote in old_text:
            findings.append(row_finding(row, "quoted text", HEAVY,
                                        f'quoted text was already in the original: "{quote}"'))
    return findings


def anchor_findings(row: ResponseRow, anchors: list[str], revision: Revision) -> list[Finding]:
    problems = (anchor_problem(comparable(anchor), revision) for anchor in anchors)
    return [row_finding(row, "paragraph anchor", HEAVY, problem) for problem in problems if problem]


def anchor_problem(anchor: str, revision: Revision) -> str | None:
    if len(anchor) < MIN_QUOTE_CHARS:
        return None
    starts = [number for number, line in enumerate(revision.new_lines, 1)
              if anchor in comparable(line)]
    if not starts and anchor not in comparable(" ".join(revision.new_lines)):
        return f'paragraph anchor not in the revision: "{anchor}"'
    if starts and not any(paragraph_changed(revision, start) for start in starts):
        return f'paragraph "{anchor}" did not change'
    return None


def paragraph_changed(revision: Revision, start: int) -> bool:
    lines = revision.new_lines
    end = next((number for number in range(start + 1, len(lines) + 1)
                if not lines[number - 1].strip()), len(lines) + 1)
    return not revision.changed.isdisjoint(range(start, end))


def comparable(text: str) -> str:
    return normal(text.translate(QUOTE_MARKS))
