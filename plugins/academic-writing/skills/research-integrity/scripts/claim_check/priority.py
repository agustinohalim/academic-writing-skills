"""Which citing sentences must be judged: high (Abstract, number, comparison or novelty cue),
a deterministic 10 % sample, the rest optional."""

import re

from .citations import strip_citations
from .sentences import Sentence

PRIORITIES = ("high", "sample", "optional")
SAMPLE_EVERY = 10
NUMBER = re.compile(r"\d")
CUE = re.compile(
    r"\b(no (?:prior |previous )?stud(?:y|ies)|first|has not been|have not been|outperform\w*|"
    r"better than|consistent with|in line with|in contrast|unlike|similar to|agree\w*|confirm\w*|"
    r"reported|showed|found|demonstrat\w*)\b", re.IGNORECASE)


def assign_priorities(citing: list[Sentence]) -> list[str]:
    priorities, remaining = [], 0
    for sentence in citing:
        if _is_high(sentence):
            priorities.append("high")
            continue
        remaining += 1
        priorities.append("sample" if remaining % SAMPLE_EVERY == 0 else "optional")
    return priorities


def _is_high(sentence: Sentence) -> bool:
    has_number = bool(NUMBER.search(strip_citations(sentence.text)))
    return sentence.in_abstract or has_number or bool(CUE.search(sentence.text))
