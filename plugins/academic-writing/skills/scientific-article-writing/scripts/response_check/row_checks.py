"""Per-row checks of the response letter: a response is given, and a change cell that claims a
revision names a location (or says no change, with a reason) whose lines, quotes, and sections the
revision bears out. A comment block without a change label is checked on its response text; when
that response states no change at all (no "revised", "added", "now", "moved", ...), what it names
is read as a pointer to existing text, so a location that did not change is only light. "The
revised manuscript" and "we revised the manuscript" are not claims about a location."""

import re

from .change_locations import (NO_CHANGE, ChangeLocations, has_location, parse_change,
                               parse_response_text)
from .findings import HEAVY, LIGHT, Finding, row_finding
from .location_checks import location_findings
from .response_table import ResponseRow
from .revision import Revision

REVISION_CLAIM = re.compile(r"\b(?:revised|added|rewritten|we have (?:changed|added|revised)|"
                            r"diperbaiki|ditambahkan|diubah)\b", re.IGNORECASE)
CHANGE_CLAIM = re.compile(rf"{REVISION_CLAIM.pattern}|\b(?:now|moved|shortened|removed|replaced|"
                          r"updated|corrected|clarified|expanded|deleted|inserted|rephrased|"
                          r"rewrote|changed|re-?ran|re-?evaluated|re-?computed|standardi[sz]ed|"
                          r"sekarang|dipindahkan|dihapus|diperjelas|diganti)\b", re.IGNORECASE)
WHOLE_MANUSCRIPT = re.compile(r"\b(?:the|our|this)\s+revised\b|\brevised\s+(?:the|our)\s+"
                              r"(?:manuscript|paper|article|submission)\b|\bnaskah\s+revisi\b",
                              re.IGNORECASE)
REASON_WORD = re.compile(r"[^\W\d_]{3,}")


def check_rows(rows: list[ResponseRow], revision: Revision) -> list[Finding]:
    return [finding for row in rows for finding in check_row(row, revision)]


def check_row(row: ResponseRow, revision: Revision) -> list[Finding]:
    locations = row_locations(row, [section.title for section in revision.sections])
    mismatches = claim_weighted(row, location_findings(row, locations, revision))
    return response_findings(row) + presence_findings(row, locations) + mismatches


def row_locations(row: ResponseRow, heading_titles: list[str]) -> ChangeLocations:
    if row.change is None:
        return parse_response_text(row.response, heading_titles)
    return parse_change(row.change, heading_titles)


def response_findings(row: ResponseRow) -> list[Finding]:
    if row.response.strip():
        return []
    return [row_finding(row, "response", HEAVY, "no response")]


def presence_findings(row: ResponseRow, locations: ChangeLocations) -> list[Finding]:
    if has_location(locations):
        return []
    if locations.no_change:
        return no_change_findings(row)
    if states(REVISION_CLAIM, row.response):
        return [row_finding(row, "location", HEAVY, "claims a change but names no location")]
    return [row_finding(row, "location", LIGHT, "names no location and does not say no change")]


def no_change_findings(row: ResponseRow) -> list[Finding]:
    if REASON_WORD.search(NO_CHANGE.sub(" ", row.response)):
        return []
    return [row_finding(row, "location", LIGHT, "no change, and the response gives no reason")]


def claim_weighted(row: ResponseRow, findings: list[Finding]) -> list[Finding]:
    if row.change is not None or states(CHANGE_CLAIM, row.response):
        return findings
    return [finding._replace(weight=LIGHT) for finding in findings]


def states(claim: re.Pattern[str], response: str) -> bool:
    return bool(claim.search(WHOLE_MANUSCRIPT.sub(" ", response)))
