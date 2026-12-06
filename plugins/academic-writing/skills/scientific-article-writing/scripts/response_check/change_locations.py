"""What a change cell points at: line ranges (L123, line 123, lines 120-125, ll. 120-125, baris
120), section references (§3.2, Section 3.2, Section Methods, or a heading name of new.md), quoted
passages, paragraph anchors (a quote after "headed", "beginning", "titled": it names where the
change is, not the new text), and figure/table references (Table 4, Tables I–VII); or an explicit
"no change". A response read as the change (a comment block without a change label) matches
heading names only as written in the heading (the Discussion, not "discussion"); those are kept
apart as mentioned sections, since prose also names sections it did not change. Where one heading
name contains another (Data Availability, Data), only the longer one counts."""

import re
from typing import NamedTuple

LINE_REF = re.compile(r"\b(?:lines?|ll\.|baris|L)\s*(\d+)(?:\s*[-–]\s*L?(\d+))?", re.IGNORECASE)
SECTION_REF = re.compile(r"(?:§\s*|\b[Ss]ection\s+|\b[Bb]agian\s+)(\d+(?:\.\d+)*|[A-Z][\w-]*)")
QUOTED = re.compile(r"\"([^\"]+)\"|“([^”]+)”")
ANCHOR_CUE = re.compile(r"\b(?:headed|beginning|begins|starting|starts|titled|entitled|called|"
                        r"named|berjudul|diawali|dimulai)(?:\s+(?:with|by|dengan))?\s*$",
                        re.IGNORECASE)
FIGURE_REF = re.compile(r"\b(?:fig(?:ure)?s?\.?|tables?|tabel|gambar)\s*S?(?:\d+|(?-i:[IVX]+)\b)",
                        re.IGNORECASE)
NO_CHANGE = re.compile(r"\b(?:no change|not changed|unchanged|tidak diubah)\b|^\s*—", re.IGNORECASE)


class ChangeLocations(NamedTuple):
    line_ranges: list[tuple[int, int]]
    sections: list[str]
    mentioned_sections: list[str]
    quotes: list[str]
    anchors: list[str]
    figures: list[str]
    no_change: bool


def parse_change(cell: str, heading_titles: list[str]) -> ChangeLocations:
    unquoted = QUOTED.sub(" ", cell)
    references = SECTION_REF.findall(unquoted) + heading_names(unquoted, heading_titles,
                                                               re.IGNORECASE)
    return build_locations(cell, list(dict.fromkeys(references)), [])


def parse_response_text(response: str, heading_titles: list[str]) -> ChangeLocations:
    unquoted = QUOTED.sub(" ", response)
    references = list(dict.fromkeys(SECTION_REF.findall(unquoted)))
    mentioned = [name for name in heading_names(unquoted, heading_titles, 0)
                 if name not in references]
    return build_locations(response, references, mentioned)


def build_locations(text: str, sections: list[str],
                    mentioned_sections: list[str]) -> ChangeLocations:
    unquoted = QUOTED.sub(" ", text)
    quotes, anchors = quoted_passages(text)
    return ChangeLocations(line_ranges=line_ranges(unquoted), sections=sections,
                           mentioned_sections=mentioned_sections, quotes=quotes, anchors=anchors,
                           figures=FIGURE_REF.findall(unquoted),
                           no_change=bool(NO_CHANGE.search(text)))


def has_location(locations: ChangeLocations) -> bool:
    return bool(locations.line_ranges or locations.sections or locations.mentioned_sections
                or locations.quotes or locations.anchors or locations.figures)


def line_ranges(text: str) -> list[tuple[int, int]]:
    return [(int(start), int(end or start)) for start, end in LINE_REF.findall(text)]


def heading_names(text: str, heading_titles: list[str], flags: int) -> list[str]:
    names = []
    for title in sorted({title for title in heading_titles if title}, key=len, reverse=True):
        pattern = re.compile(rf"\b{re.escape(title)}\b", flags)
        if pattern.search(text):
            names.append(title)
            text = pattern.sub(" ", text)
    return sorted(names, key=heading_titles.index)


def quoted_passages(text: str) -> tuple[list[str], list[str]]:
    quotes, anchors = [], []
    for match in QUOTED.finditer(text):
        passage = match.group(1) or match.group(2)
        if ANCHOR_CUE.search(text[:match.start()]):
            anchors.append(passage)
        else:
            quotes.append(passage)
    return quotes, anchors
