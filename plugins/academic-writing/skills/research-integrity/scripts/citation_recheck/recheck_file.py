"""The reduced manuscript: "# Re-check after revision", an "## Abstract" heading only when a kept
paragraph came from the abstract (then "## Main text" before the other paragraphs, so they are
not read as abstract), the kept paragraphs in order, each after <!-- new.md line N -->, then
"## References" with every entry a kept paragraph cites and every new or changed entry, in the
original order and text. A numbered list keeps its original numbers, written as "- [12] text",
so [12] in a kept paragraph still points to its entry; the numbers come from the markers of the
new reference list, else from the position when the markers do not line up with the entries."""

import re

import verify_references as vr

from .kept_paragraphs import KeptParagraph

TITLE = "# Re-check after revision"
ABSTRACT_HEADING = "## Abstract"
MAIN_TEXT_HEADING = "## Main text"
REFERENCES_HEADING = "## References"
NUMBER_MARKER = re.compile(r"^\s*(?:[-*+•]\s+)?(?:\[(\d{1,3})\]|(\d{1,3})[.)])\s+")


def recheck_markdown(kept: list[KeptParagraph], new_lines: list[str], entries: list[dict],
                     rechecked: set[int]) -> str:
    listed = sorted(rechecked.union(*(paragraph.cited for paragraph in kept)))
    lines = [TITLE, ""] + _body_section(kept) + [REFERENCES_HEADING, ""]
    lines += _reference_section(new_lines, entries, listed)
    return "\n".join(lines)


def _body_section(kept: list[KeptParagraph]) -> list[str]:
    abstract = [paragraph for paragraph in kept if paragraph.lines[0].in_abstract]
    main_text = [paragraph for paragraph in kept if not paragraph.lines[0].in_abstract]
    if not abstract:
        return _paragraph_lines(main_text)
    lines = [ABSTRACT_HEADING, ""] + _paragraph_lines(abstract)
    return lines + ([MAIN_TEXT_HEADING, ""] + _paragraph_lines(main_text) if main_text else [])


def _paragraph_lines(kept: list[KeptParagraph]) -> list[str]:
    return [text for paragraph in kept
            for text in [f"<!-- new.md line {paragraph.lines[0].number} -->",
                         *(line.text for line in paragraph.lines), ""]]


def _reference_section(new_lines: list[str], entries: list[dict], listed: list[int]) -> list[str]:
    numbers = _original_numbers(new_lines, len(entries))
    texts = [entries[index]["text"] if numbers is None
             else _numbered_text(numbers[index], entries[index]["text"]) for index in listed]
    return [line for text in texts for line in (text, "")]


def _original_numbers(new_lines: list[str], entry_count: int) -> list[int] | None:
    section = vr.find_section("\n".join(new_lines)) or []
    markers = [marker for marker in map(NUMBER_MARKER.match, section) if marker]
    if not markers:
        return None
    if len(markers) != entry_count:
        return list(range(1, entry_count + 1))
    return [int(marker.group(1) or marker.group(2)) for marker in markers]


def _numbered_text(number: int, text: str) -> str:
    return f"- [{number}] {NUMBER_MARKER.sub('', text, count=1)}"
