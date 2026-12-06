"""One claim per (citing sentence, cited entry), with its source, candidate passages, and
priority. A manuscript that cannot be read or has no reference-list heading raises
ClaimInputError."""

from typing import NamedTuple

import verify_references as vr
from manuscript_body import body_lines

from .citations import Citation, find_citations, match_entry, strip_citations
from .errors import ClaimInputError
from .passages import top_passages
from .priority import assign_priorities
from .sentences import Sentence, split_sentences
from .sources import SourceText, locate_source, read_source

LocatedSource = tuple[str | None, SourceText | None]
NO_HEADING = ("no reference-list heading found (Daftar Pustaka, Referensi, References, "
              "Bibliography...); add one before the list")


class CitingPair(NamedTuple):
    sentence: Sentence
    priority: str
    citation: Citation
    entry_index: int | None


def collect_claims(manuscript: str, sources_dir: str, mapping: dict[str, str],
                   text_dir: str) -> list[dict]:
    entries = _reference_entries(manuscript)
    pairs = _citing_pairs(manuscript, entries)
    cited = {pair.entry_index for pair in pairs if pair.entry_index is not None}
    sources = {index: _source(entries[index], sources_dir, mapping, text_dir) for index in cited}
    return [{"id": f"C{number:03d}", **_claim_fields(pair, entries, sources)}
            for number, pair in enumerate(pairs, 1)]


def _reference_entries(manuscript: str) -> list[dict]:
    try:
        return vr.load_entries(manuscript, whole=False)
    except SystemExit as error:
        raise ClaimInputError(f"{manuscript}: {NO_HEADING}") from error
    except OSError as error:
        raise ClaimInputError(f"cannot read {manuscript}: {error}") from error


def _citing_pairs(manuscript: str, entries: list[dict]) -> list[CitingPair]:
    citing = _citing_sentences(manuscript)
    priorities = assign_priorities([sentence for sentence, _ in citing])
    return [CitingPair(sentence, priority, citation, entry_index)
            for (sentence, citations), priority in zip(citing, priorities)
            for citation, entry_index in _distinct_entries(citations, entries)]


def _citing_sentences(manuscript: str) -> list[tuple[Sentence, list[Citation]]]:
    with open(manuscript, encoding="utf-8", errors="replace") as handle:
        lines = handle.read().splitlines()
    body = [line._replace(text="") if line.is_table else line for line in body_lines(lines)]
    found = [(sentence, find_citations(sentence.text)) for sentence in split_sentences(body)]
    return [(sentence, citations) for sentence, citations in found if citations]


def _distinct_entries(citations: list[Citation],
                      entries: list[dict]) -> list[tuple[Citation, int | None]]:
    seen, distinct = set(), []
    for citation in citations:
        entry_index = match_entry(citation, entries)
        key = citation.text if entry_index is None else entry_index
        if key not in seen:
            seen.add(key)
            distinct.append((citation, entry_index))
    return distinct


def _source(entry: dict, sources_dir: str, mapping: dict[str, str],
            text_dir: str) -> LocatedSource:
    path = locate_source(entry, sources_dir, mapping)
    return path, read_source(path, text_dir) if path else None


def _claim_fields(pair: CitingPair, entries: list[dict],
                  sources: dict[int, LocatedSource]) -> dict:
    fields = {"line": pair.sentence.line, "sentence": pair.sentence.text,
              "citation": pair.citation.text, "entry": "", "source": None,
              "source_status": "no_entry", "priority": pair.priority, "passages": [],
              "verdict": None, "note": ""}
    if pair.entry_index is None:
        return fields
    path, source_text = sources[pair.entry_index]
    fields.update(entry=entries[pair.entry_index]["text"], source=path, source_status="not_found")
    if source_text:
        passages = top_passages(strip_citations(pair.sentence.text), source_text.pages)
        fields.update(source_status=source_text.status, note=source_text.message,
                      passages=[passage._asdict() for passage in passages])
    return fields
