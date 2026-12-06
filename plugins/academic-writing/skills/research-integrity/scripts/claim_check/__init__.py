"""Claim-to-source check: citing sentences paired with passages from the cited sources, and the
verdict report. Usage failures raise ClaimInputError. The citation finder, the sentence splitter,
the content-word filter, and the source reader are public too, for other skills' checkers."""

from .citations import Citation, find_citations, match_entry, strip_citations
from .collect_claims import collect_claims
from .errors import ClaimInputError
from .passages import content_words
from .sentences import Sentence, split_sentences
from .sources import SourceText, read_source
from .verdict_report import heavy_items, invalid_verdicts, report_md
from .worksheet import load_claims, write_worksheet

__all__ = ["Citation", "ClaimInputError", "Sentence", "SourceText", "collect_claims",
           "content_words", "find_citations", "heavy_items", "invalid_verdicts", "load_claims",
           "match_entry", "read_source", "report_md", "split_sentences", "strip_citations",
           "write_worksheet"]
