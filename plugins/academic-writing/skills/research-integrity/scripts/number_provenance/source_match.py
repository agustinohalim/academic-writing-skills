"""Whether a printed number has a source among the results values: equal after normalising the
sign, equal after rounding to the printed decimals (statistics_recheck.rounds_to), or the same
quantity as a percentage and a proportion (81% and 0.8123; 0.81 and 81.2%). No tolerance beyond
the rounding of the printed number. Only the results values nearest the printed one are
compared, found by bisection in the sorted lists: if the nearest does not round to it, no
value does."""

import bisect

from statistics_recheck import rounds_to

from .manuscript_numbers import PrintedNumber, plain_digits
from .result_values import ResultValues

PERCENT = 100.0


def is_sourced(number: PrintedNumber, results: ResultValues) -> bool:
    printed = plain_digits(number.token)
    return any(rounds_to(candidate, printed) for candidate in _candidates(number, results))


def _candidates(number: PrintedNumber, results: ResultValues) -> list[float]:
    same_scale = _nearest(results.values, number.value)
    if number.is_percent:
        as_percent = _nearest(results.values, number.value / PERCENT)
        return same_scale + [value * PERCENT for value in as_percent]
    as_proportion = _nearest(results.percents, number.value * PERCENT)
    return same_scale + [value / PERCENT for value in as_proportion]


def _nearest(sorted_values: list[float], target: float) -> list[float]:
    index = bisect.bisect_left(sorted_values, target)
    return sorted_values[max(0, index - 1):index + 1]
