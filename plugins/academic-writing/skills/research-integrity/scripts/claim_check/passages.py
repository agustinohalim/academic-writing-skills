"""Candidate passages of a source for one claim: ~80-word windows ranked by shared content
words and numbers. content_words (4+ letters, English stopwords dropped) is also what
scientific-article-writing's response check uses to pair reviewer comments with responses."""

import re
from typing import NamedTuple

WINDOW_WORDS = 80
NUMBER_WEIGHT = 2
CONTENT_WORD = re.compile(r"[^\W\d_]{4,}")
NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
PARAGRAPH_BREAK = re.compile(r"\n\s*\n")
STOPWORDS = frozenset("""
about above after again also among based because been before being between both could does
each from have however into many more most much only other over same should since some such
than that their them then there these they this those through under used using very were what
when where which while will with within without would your
""".split())


class Passage(NamedTuple):
    page: int
    text: str
    score: int


def top_passages(claim: str, pages: list[str], keep: int = 3) -> list[Passage]:
    claim_words, claim_numbers = content_words(claim), _numbers(claim)
    scored = [Passage(page, window, _score(window, claim_words, claim_numbers))
              for page, page_text in enumerate(pages, 1) for window in _windows(page_text)]
    matching = [passage for passage in scored if passage.score > 0]
    return sorted(matching, key=lambda passage: -passage.score)[:keep]


def _score(window: str, claim_words: set[str], claim_numbers: set[str]) -> int:
    shared_words = claim_words & content_words(window)
    shared_numbers = claim_numbers & _numbers(window)
    return len(shared_words) + NUMBER_WEIGHT * len(shared_numbers)


def _windows(page_text: str) -> list[str]:
    windows = []
    for paragraph in PARAGRAPH_BREAK.split(page_text):
        words = paragraph.split()
        windows += [" ".join(words[start:start + WINDOW_WORDS])
                    for start in range(0, len(words), WINDOW_WORDS)]
    return windows


def content_words(text: str) -> set[str]:
    return {word for word in CONTENT_WORD.findall(text.lower()) if word not in STOPWORDS}


def _numbers(text: str) -> set[str]:
    return set(NUMBER.findall(text))
