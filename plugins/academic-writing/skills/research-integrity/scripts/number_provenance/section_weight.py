"""The section each line sits in and the weight of an unsourced number there. Headings are read
from the raw lines, because body_lines blanks them; a ### heading keeps its ## parent, so the
section of "### Accuracy" under "## Results" is "Results / Accuracy". HEAVY in the Abstract, in a
table row, or in a section whose ## or ### heading contains "Results"; light elsewhere
(Introduction, Methods, Discussion hold design facts and numbers from the literature)."""

import verify_references as vr
from manuscript_body import BodyLine

HEAVY, LIGHT = "heavy", "light"
RESULTS_WORD = "results"
SECTION_LEVELS = (2, 3)
SECTION_SEPARATOR = " / "


def sections_by_line(raw_lines: list[str]) -> dict[int, str]:
    sections, path = {}, {}
    for number, line in enumerate(raw_lines, 1):
        heading = vr.MD_HEADING.match(line.strip())
        if heading and len(heading.group(1)) in SECTION_LEVELS:
            path = _enter(path, len(heading.group(1)), vr.heading_text(line))
        sections[number] = SECTION_SEPARATOR.join(path.values())
    return sections


def weight(line: BodyLine, section: str) -> str:
    if line.in_abstract or line.is_table or RESULTS_WORD in section.lower():
        return HEAVY
    return LIGHT


def _enter(path: dict[int, str], level: int, title: str) -> dict[int, str]:
    return {**{outer: name for outer, name in path.items() if outer < level}, level: title}
