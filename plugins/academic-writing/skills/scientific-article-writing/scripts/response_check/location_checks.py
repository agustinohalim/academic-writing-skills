"""Checks a row's named locations against the revision: a cited line must have a changed line
within two lines, quoted passages and paragraph anchors must bear out the change (quote_checks),
and a cited section must exist and contain a changed line. A section only mentioned in response
prose (a heading name, not "Section 3.2") that did not change is light."""

from .change_locations import ChangeLocations
from .findings import HEAVY, LIGHT, Finding, row_finding
from .quote_checks import anchor_findings, quote_findings
from .response_table import ResponseRow
from .revision import Revision, Section

NEAR_LINES = 2


def location_findings(row: ResponseRow, locations: ChangeLocations,
                      revision: Revision) -> list[Finding]:
    return (line_findings(row, locations.line_ranges, revision)
            + quote_findings(row, locations.quotes, revision)
            + anchor_findings(row, locations.anchors, revision)
            + section_findings(row, locations.sections, revision, HEAVY)
            + section_findings(row, locations.mentioned_sections, revision, LIGHT))


def line_findings(row: ResponseRow, ranges: list[tuple[int, int]],
                  revision: Revision) -> list[Finding]:
    findings = []
    for start, end in ranges:
        cited = f"line {start}" if start == end else f"lines {start}-{end}"
        if end > len(revision.new_lines):
            findings.append(row_finding(row, "cited line", HEAVY, f"{cited} is past the end of the "
                                        f"revision ({len(revision.new_lines)} lines)"))
        elif not changed_near(revision, start, end):
            findings.append(row_finding(row, "cited line", HEAVY, f"{cited} did not change"))
    return findings


def section_findings(row: ResponseRow, sections: list[str], revision: Revision,
                     unchanged_weight: str) -> list[Finding]:
    findings = []
    for reference in sections:
        section = find_section(revision.sections, reference)
        if section is None:
            findings.append(row_finding(row, "section", LIGHT,
                                        f"section {reference} not found in the revision"))
        elif revision.changed.isdisjoint(range(section.start, section.end + 1)):
            findings.append(row_finding(row, "section", unchanged_weight,
                                        f"section {reference} unchanged"))
    return findings


def changed_near(revision: Revision, start: int, end: int) -> bool:
    return not revision.changed.isdisjoint(range(start - NEAR_LINES, end + NEAR_LINES + 1))


def find_section(sections: list[Section], reference: str) -> Section | None:
    return next((section for section in sections if section_matches(section, reference)), None)


def section_matches(section: Section, reference: str) -> bool:
    if reference[0].isdigit():
        number = section.number or ""
        return number == reference or number.startswith(reference + ".")
    return reference.lower() in section.title.lower()
