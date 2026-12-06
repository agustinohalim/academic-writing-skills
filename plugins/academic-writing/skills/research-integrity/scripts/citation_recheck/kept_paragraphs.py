"""Body paragraphs of the new version that need their citations re-checked: those citing a new
or changed entry, and those whose text changed (absent, normalised, from the old body) and cite
anything. Paragraphs come from manuscript_body.body_paragraphs; citations from claim_check."""

from typing import NamedTuple

import claim_check
import verify_references as vr
from manuscript_body import BodyLine, body_lines, body_paragraphs


class KeptParagraph(NamedTuple):
    lines: list[BodyLine]
    cited: list[int]


def kept_paragraphs(new_lines: list[str], old_lines: list[str], entries: list[dict],
                    rechecked: set[int]) -> list[KeptParagraph]:
    old_text = _old_body_text(old_lines)
    kept = []
    for paragraph in body_paragraphs(body_lines(new_lines)):
        citations = claim_check.find_citations(_paragraph_text(paragraph))
        cited = _cited_entries(citations, entries)
        if citations and (rechecked.intersection(cited) or _text_changed(paragraph, old_text)):
            kept.append(KeptParagraph(paragraph, cited))
    return kept


def _old_body_text(old_lines: list[str]) -> str:
    return "\n".join(vr.norm(_paragraph_text(paragraph))
                     for paragraph in body_paragraphs(body_lines(old_lines)))


def _paragraph_text(paragraph: list[BodyLine]) -> str:
    return " ".join(line.text.strip() for line in paragraph)


def _cited_entries(citations: list[claim_check.Citation], entries: list[dict]) -> list[int]:
    matched = {claim_check.match_entry(citation, entries) for citation in citations}
    return sorted(index for index in matched if index is not None)


def _text_changed(paragraph: list[BodyLine], old_text: str) -> bool:
    return vr.norm(_paragraph_text(paragraph)) not in old_text
