"""Spans of a body line that print digits but are not results values: citation brackets,
cross-references (Table 2, Fig. 3, Figure 3, Section 4.1, §4.1, Eq. (2), S5, Supplementary
Table S3), DOIs, URLs, version strings, dates, code in backticks, and identifiers such as
ResNet50, CO2, F1. A backtick span holding only a number (`0.576`, `81%`, `p < 0.05`) is a
styled value, not code: only its backticks are blanked. Blanked with spaces, so the remaining
numbers keep their printed offsets.
The patterns run in order: a version string is blanked before the identifier pattern would cut
v2.11.3 into v2 and .11.3."""

import re

MONTH = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
         r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?")
REFERENCE_NUMBER = r"\(?S?\d+(?:\.\d+)*[a-z]?\)?"
REFERENCE_WORD = (r"(?:Supplementary\s+)?(?:Tables?|Figs?\.?|Figures?|Sections?|Sec\.|Eqs?\.?|"
                  r"Equations?|Appendix|Algorithms?|Chapters?|Steps?|Panels?)")

CODE_SPAN = re.compile(r"`[^`]*`")
CODE_LIKE = re.compile(r"[A-Za-z]{2}|[_(=]")

EXCLUDED_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?:https?://|www\.)\S+"),
    re.compile(r"(?:\bdoi:\s*)?\b10\.\d{4,9}/\S+", re.I),
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(rf"\b\d{{1,2}}\s+{MONTH}\s+\d{{4}}\b"),
    re.compile(rf"\b{MONTH}\s+\d{{1,2}},?\s+\d{{4}}\b"),
    re.compile(r"\b[vV]\d+(?:\.\d+)*\b"),
    re.compile(r"\b\d+\.\d+\.\d+(?:\.\d+)*\b"),
    re.compile(r"\b(?:version|release|Python)\s+\d+(?:\.\d+)+", re.I),
    re.compile(rf"\b{REFERENCE_WORD}\s*{REFERENCE_NUMBER}"
               rf"(?:\s*(?:[-–,]|and|&)\s*{REFERENCE_NUMBER})*", re.I),
    re.compile(r"§+\s*\d+(?:\.\d+)*"),
    re.compile(r"\[\s*\d+(?:\s*[-–,;]\s*\d+)*\s*\]"),
    re.compile(r"\b[A-Za-z][A-Za-z_]*(?:-?\d+\w*)+"),
)


def blank_excluded(text: str) -> str:
    text = CODE_SPAN.sub(_blank_code_span, text)
    for pattern in EXCLUDED_PATTERNS:
        text = pattern.sub(_blank, text)
    return text


def _blank(match: re.Match[str]) -> str:
    return " " * len(match.group(0))


def _blank_code_span(match: re.Match[str]) -> str:
    content = match.group(0)[1:-1]
    if CODE_LIKE.search(content):
        return _blank(match)
    return f" {content} "
