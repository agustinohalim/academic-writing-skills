"""Proportions reported as "A of B" or "A/B" next to a fraction or percentage that A/B must
round to."""

import re
from typing import NamedTuple

from .reported_number import parse_number, rounds_to

VALUE = r"(?P<value>\d+(?:\.\d+)?|\.\d+)\s*(?P<percent>%?)"
OF_PAIR = re.compile(r"(?<![\d.])(?P<part>\d+)\s+of\s+(?P<whole>\d+)(?![\d]|\.\d)")
SLASH_PAIR = re.compile(r"(?<![\d./])(?P<part>\d+)/(?P<whole>\d+)(?![\d/]|\.\d)")
OF_VALUE = re.compile(rf"(?:\(|,|=|\bor\b)\s*{VALUE}")
SLASH_VALUE = re.compile(rf"\s*\(\s*{VALUE}")
OF_WINDOW, SLASH_WINDOW = 25, 0
FORMS = ((OF_PAIR, OF_VALUE, OF_WINDOW), (SLASH_PAIR, SLASH_VALUE, SLASH_WINDOW))


class ReportedProportion(NamedTuple):
    text: str
    part: int
    whole: int
    value: str
    is_percent: bool


def check_proportions(line: str) -> list[str]:
    return [message for proportion in _reported_proportions(line)
            if (message := _inconsistency(proportion))]


def _reported_proportions(line: str) -> list[ReportedProportion]:
    found = []
    for pair_pattern, value_pattern, window in FORMS:
        found += [_reported_proportion(pair, value) for pair in pair_pattern.finditer(line)
                  if (value := value_pattern.search(line, pair.end()))
                  and value.start() - pair.end() <= window]
    return found


def _reported_proportion(pair: re.Match[str], value: re.Match[str]) -> ReportedProportion:
    return ReportedProportion(pair.group(0), int(pair["part"]), int(pair["whole"]),
                              value["value"], value["percent"] == "%")


def _inconsistency(proportion: ReportedProportion) -> str:
    if not _is_testable(proportion):
        return ""
    scale, unit = (100, "%") if proportion.is_percent else (1, "")
    computed = scale * proportion.part / proportion.whole
    if rounds_to(computed, proportion.value):
        return ""
    return f"{proportion.text} = {computed:.4g}{unit}, reported {proportion.value}{unit}"


def _is_testable(proportion: ReportedProportion) -> bool:
    is_fraction = proportion.is_percent or parse_number(proportion.value) <= 1
    return 0 < proportion.whole and proportion.part <= proportion.whole and is_fraction
