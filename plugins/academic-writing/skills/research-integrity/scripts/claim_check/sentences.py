"""Sentences of the body with the line each starts on; no split after e.g., i.e., et al., Fig.,
vs., or inside decimals."""

import bisect
import itertools
import re
from typing import NamedTuple

from manuscript_body import BodyLine

BOUNDARY = re.compile(r"[.!?][\"'’”)\]]*\s+(?=[\"'“‘(\[]?[A-Z0-9])")
NO_SPLIT_AFTER = re.compile(r"(?:\b(?:e\.g|i\.e|et al|Figs?|Eqs?|vs|cf)|(?<![\w.])[A-Z])\.$")
LOOKBACK = 10


class Sentence(NamedTuple):
    line: int
    text: str
    in_abstract: bool


def split_sentences(body: list[BodyLine]) -> list[Sentence]:
    return [sentence for paragraph in _paragraphs(body) for sentence in _split_paragraph(paragraph)]


def _paragraphs(body: list[BodyLine]) -> list[list[BodyLine]]:
    paragraphs, current = [], []
    for line in body:
        if line.text.strip():
            current.append(line)
        elif current:
            paragraphs.append(current)
            current = []
    return paragraphs + [current] if current else paragraphs


def _split_paragraph(paragraph: list[BodyLine]) -> list[Sentence]:
    pieces = [line.text.strip() for line in paragraph]
    offsets = list(itertools.accumulate((len(piece) + 1 for piece in pieces[:-1]), initial=0))
    text = " ".join(pieces)
    starts = _sentence_starts(text)
    first_lines = [paragraph[bisect.bisect_right(offsets, start) - 1] for start in starts]
    return [Sentence(line.number, text[start:end].strip(), line.in_abstract)
            for line, start, end in zip(first_lines, starts, starts[1:] + [len(text)])]


def _sentence_starts(text: str) -> list[int]:
    return [0] + [boundary.end() for boundary in BOUNDARY.finditer(text)
                  if not _ends_with_abbreviation(text, boundary.start())]


def _ends_with_abbreviation(text: str, period: int) -> bool:
    return bool(NO_SPLIT_AFTER.search(text[max(0, period - LOOKBACK):period + 1]))
