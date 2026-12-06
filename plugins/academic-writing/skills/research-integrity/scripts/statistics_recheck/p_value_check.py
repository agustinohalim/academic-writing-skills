"""Test statistics reported with a p value, recomputed over the rounding interval of the
statistic. A statistic no distribution allows (zero degrees of freedom, |r| of 1 or more even
after rounding) is reported as impossible instead of recomputed."""

import math
import re
from typing import NamedTuple

from .reported_number import FLOAT_SLACK, half_unit, parse_number
from .tail_probability import two_tailed_r, two_tailed_t, two_tailed_z, upper_chi2, upper_f

NUMBER = r"[−–-]?\s?(?:\d+(?:\.\d+)?|\.\d+)"
DF = r"\d+(?:\.\d+)?"
STATISTIC = {
    "t": re.compile(rf"\bt\s*\(\s*(?P<dfs>{DF})\s*\)\s*=\s*(?P<value>{NUMBER})"),
    "F": re.compile(rf"\bF\s*\(\s*(?P<dfs>{DF}\s*,\s*{DF})\s*\)\s*=\s*(?P<value>{NUMBER})"),
    "chi2": re.compile(rf"(?:χ²|χ2|\bchi2|\bX2)\s*\(\s*(?P<dfs>{DF})\s*(?:,\s*N\s*=\s*\d+\s*)?\)"
                       rf"\s*=\s*(?P<value>{NUMBER})"),
    "z": re.compile(rf"\bz\s*=\s*(?P<value>{NUMBER})"),
    "r": re.compile(rf"\br\s*\(\s*(?P<dfs>{DF})\s*\)\s*=\s*(?P<value>{NUMBER})"),
}
TAIL = {"t": two_tailed_t, "F": upper_f, "chi2": upper_chi2, "z": two_tailed_z, "r": two_tailed_r}
# A printed r of 1.00 or .9995 may round from just below 1; only the low end must be a valid r.
UPPER_LIMIT = {"r": math.nextafter(1.0, 0.0)}
P_VALUE = re.compile(rf"\bp\s*(?P<operator>[=<>≤≥])\s*(?P<value>{NUMBER})")
P_WINDOW = 40
ALPHA = 0.05


class ReportedTest(NamedTuple):
    kind: str
    text: str
    statistic: str
    dfs: list[float]
    operator: str
    p: str


def check_p_values(line: str) -> list[str]:
    return [message for test in _reported_tests(line) if (message := _inconsistency(test))]


def _reported_tests(line: str) -> list[ReportedTest]:
    statistics = [(kind, match) for kind, pattern in STATISTIC.items()
                  for match in pattern.finditer(line)]
    return [_reported_test(kind, statistic, p_value) for kind, statistic in statistics
            if (p_value := _following_p_value(line, statistic.end()))]


def _following_p_value(line: str, statistic_end: int) -> re.Match[str] | None:
    p_value = P_VALUE.search(line, statistic_end)
    return p_value if p_value and p_value.start() - statistic_end <= P_WINDOW else None


def _reported_test(kind: str, statistic: re.Match[str], p_value: re.Match[str]) -> ReportedTest:
    dfs = [float(df) for df in re.findall(DF, statistic.groupdict().get("dfs") or "")]
    return ReportedTest(kind, statistic.group(0), statistic["value"], dfs,
                        p_value["operator"], p_value["value"])


def _inconsistency(test: ReportedTest) -> str:
    try:
        low, high = _p_interval(test.kind, test.statistic, test.dfs)
        recomputed = _tail_at(test.kind, abs(parse_number(test.statistic)), test.dfs)
    except ValueError as error:
        return f"{test.text}: impossible as reported ({error})"
    if _is_consistent(test.operator, test.p, low, high):
        return ""
    message = f"{test.text}, p {test.operator} {test.p}: recomputed p = {recomputed:.4f}"
    if _is_decision_error(test.operator, parse_number(test.p), recomputed):
        message += "; decision error: reported and recomputed p fall on different sides of 0.05"
    return message


def _p_interval(kind: str, statistic: str, dfs: list[float]) -> tuple[float, float]:
    value, half = abs(parse_number(statistic)), half_unit(statistic)
    return _tail_at(kind, value + half, dfs), TAIL[kind](max(value - half, 0.0), *dfs)


def _tail_at(kind: str, value: float, dfs: list[float]) -> float:
    return TAIL[kind](min(value, UPPER_LIMIT.get(kind, math.inf)), *dfs)


def _is_consistent(operator: str, reported: str, low: float, high: float) -> bool:
    p = parse_number(reported)
    if operator == "=":
        half = half_unit(reported) + FLOAT_SLACK
        return low <= p + half and high >= p - half
    if operator == "<":
        return low < p
    if operator == "≤":
        return low <= p
    if operator == ">":
        return high > p
    return high >= p


def _is_decision_error(operator: str, reported: float, recomputed: float) -> bool:
    if operator == "=":
        claims_significant = reported < ALPHA
    else:
        claims_significant = operator in "<≤" and reported <= ALPHA
    return claims_significant != (recomputed < ALPHA)
