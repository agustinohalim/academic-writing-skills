"""Regularised incomplete beta (continued fraction, modified Lentz) and upper incomplete gamma
(series or continued fraction), math only."""

import math
from typing import NamedTuple

EPSILON = 1e-15
TINY = 1e-300
MAX_ITERATIONS = 1000


class LentzRatios(NamedTuple):
    denominator: float
    numerator: float


def regularized_beta(x: float, a: float, b: float) -> float:
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    log_front = (math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                 + a * math.log(x) + b * math.log1p(-x))
    front = math.exp(log_front)
    if x < (a + 1) / (a + b + 2):
        return front * _beta_continued_fraction(x, a, b) / a
    return 1 - front * _beta_continued_fraction(1 - x, b, a) / b


def regularized_gamma_upper(a: float, x: float) -> float:
    if x <= 0:
        return 1.0
    if x < a + 1:
        return 1 - _gamma_series(a, x)
    return _gamma_continued_fraction(a, x)


def _beta_continued_fraction(x: float, a: float, b: float) -> float:
    ratios = LentzRatios(1 / _nonzero(1 - (a + b) * x / (a + 1)), 1.0)
    fraction = ratios.denominator
    for step in range(1, MAX_ITERATIONS + 1):
        even = step * (b - step) * x / ((a + 2 * step - 1) * (a + 2 * step))
        ratios, even_factor = _lentz_step(even, 1.0, ratios)
        odd = -(a + step) * (a + b + step) * x / ((a + 2 * step) * (a + 2 * step + 1))
        ratios, odd_factor = _lentz_step(odd, 1.0, ratios)
        fraction *= even_factor * odd_factor
        if abs(odd_factor - 1) < EPSILON:
            break
    return fraction


def _gamma_series(a: float, x: float) -> float:
    term = total = 1 / a
    shifted = a
    for _ in range(MAX_ITERATIONS):
        shifted += 1
        term *= x / shifted
        total += term
        if abs(term) < abs(total) * EPSILON:
            break
    return total * _gamma_prefactor(a, x)


def _gamma_continued_fraction(a: float, x: float) -> float:
    base = x + 1 - a
    ratios = LentzRatios(1 / _nonzero(base), 1 / TINY)
    fraction = ratios.denominator
    for step in range(1, MAX_ITERATIONS + 1):
        base += 2
        ratios, factor = _lentz_step(-step * (step - a), base, ratios)
        fraction *= factor
        if abs(factor - 1) < EPSILON:
            break
    return fraction * _gamma_prefactor(a, x)


def _gamma_prefactor(a: float, x: float) -> float:
    return math.exp(-x + a * math.log(x) - math.lgamma(a))


def _lentz_step(coefficient: float, base: float,
                ratios: LentzRatios) -> tuple[LentzRatios, float]:
    denominator = 1 / _nonzero(base + coefficient * ratios.denominator)
    numerator = _nonzero(base + coefficient / ratios.numerator)
    return LentzRatios(denominator, numerator), denominator * numerator


def _nonzero(value: float) -> float:
    return value if abs(value) >= TINY else TINY
