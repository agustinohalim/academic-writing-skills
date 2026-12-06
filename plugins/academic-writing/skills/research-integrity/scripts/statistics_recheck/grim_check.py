"""GRIM: whether a mean of integer-valued data is possible for N scores of a given number of
items. A mean that is not a number, or N or items below 1, raises ValueError."""

from .reported_number import decimals, parse_number, rounds_to


def grim_verdict(mean: str, n: int, items: int = 1) -> str:
    if n < 1 or items < 1:
        raise ValueError(f"N and items per score must be at least 1, got N = {n}, items = {items}")
    value, scores = parse_number(mean), n * items
    if scores >= 10 ** decimals(mean):
        return "not testable"
    nearest_total = round(value * scores)
    totals = (nearest_total - 1, nearest_total, nearest_total + 1)
    if any(rounds_to(total / scores, mean) for total in totals):
        return "consistent"
    return "inconsistent"
