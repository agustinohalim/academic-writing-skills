"""Citations in a sentence (author-year and numeric) and the reference entry each one points to."""

import os
import re
import sys
from typing import NamedTuple

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..",
                                "manuscript-proofreading", "scripts"))
import check_manuscript_en as cm  # noqa: E402
import verify_references as vr  # noqa: E402

BRACKET = re.compile(r"\[[^\[\]]*\]")


class Citation(NamedTuple):
    text: str
    number: int | None
    surname: str | None
    year: str | None


def find_citations(sentence: str) -> list[Citation]:
    numeric = [Citation(f"[{number}]", number, None, None) for number in cm.nomor_sitasi(sentence)]
    return _author_year_citations(sentence) + numeric


def strip_citations(sentence: str) -> str:
    for pattern in (cm.SITASI_NARASI, cm.SITASI_KURUNG):
        sentence = pattern.sub(" ", sentence)
    sentence = BRACKET.sub(_blank_if_numeric, sentence)
    return re.sub(r"\s+", " ", sentence).strip()


def match_entry(citation: Citation, entries: list[dict]) -> int | None:
    if citation.number is not None:
        return _numbered_entry(citation.number, entries)
    return _author_year_entry(citation, entries)


def _author_year_citations(sentence: str) -> list[Citation]:
    found = [Citation(part.strip(), None, name.group(1).split()[-1], name.group(2))
             for bracket in cm.SITASI_KURUNG.finditer(sentence)
             for part in bracket.group(1).split(";")
             if (name := cm.PENGGAL.search(part))]
    found += [Citation(narrative.group(0).rstrip(",;"), None, narrative.group(1).split()[0],
                       narrative.group(2))
              for narrative in cm.SITASI_NARASI.finditer(sentence)]
    return [citation for citation in found if _is_author_name(citation.surname)]


def _is_author_name(word: str) -> bool:
    return word not in cm.BUKAN_NAMA and not any(char.isdigit() for char in word)


def _numbered_entry(number: int, entries: list[dict]) -> int | None:
    marked = re.compile(rf"\s*(?:\[{number}\]|{number}[.)])\s")
    for index, entry in enumerate(entries):
        if marked.match(entry["text"]):
            return index
    return number - 1 if 0 < number <= len(entries) else None


def _author_year_entry(citation: Citation, entries: list[dict]) -> int | None:
    surname = vr.norm(citation.surname)
    for index, entry in enumerate(entries):
        if surname in vr.norm(entry["author"]).split() and _same_year(citation.year, entry):
            return index
    return None


def _same_year(cited_year: str, entry: dict) -> bool:
    if entry["year"] is None:
        return False
    suffixed = re.search(rf"\b{entry['year']}[a-z]\b", entry["text"])
    entry_year = suffixed.group(0) if suffixed else str(entry["year"])
    return cited_year == entry_year or (not suffixed and cited_year[:4] == entry_year)


def _blank_if_numeric(bracket: re.Match[str]) -> str:
    return " " if cm.nomor_sitasi(bracket.group(0)) else bracket.group(0)
