"""Tail probabilities of t, z, r (two-tailed), F and chi-square (upper tail), accurate to about
1e-10. Degrees of freedom must be positive, r must lie strictly between -1 and 1, and F and
chi-square must not be negative; anything else raises ValueError."""

import math

from .regularized_incomplete import regularized_beta, regularized_gamma_upper


def two_tailed_t(t: float, df: float) -> float:
    _require_positive_df(df)
    return regularized_beta(df / (df + t * t), df / 2, 0.5)


def two_tailed_z(z: float) -> float:
    return math.erfc(abs(z) / math.sqrt(2))


def two_tailed_r(r: float, df: float) -> float:
    if not -1 < r < 1:
        raise ValueError(f"r must lie strictly between -1 and 1, got {r:g}")
    _require_positive_df(df)
    return two_tailed_t(r * math.sqrt(df / (1 - r * r)), df)


def upper_f(f: float, df1: float, df2: float) -> float:
    _require_non_negative("F", f)
    _require_positive_df(df1, df2)
    return regularized_beta(df2 / (df2 + df1 * f), df2 / 2, df1 / 2)


def upper_chi2(chi2: float, df: float) -> float:
    _require_non_negative("chi-square", chi2)
    _require_positive_df(df)
    return regularized_gamma_upper(df / 2, chi2 / 2)


def _require_positive_df(*dfs: float) -> None:
    if not all(df > 0 for df in dfs):
        shown = ", ".join(f"{df:g}" for df in dfs)
        raise ValueError(f"degrees of freedom must be positive, got {shown}")


def _require_non_negative(name: str, value: float) -> None:
    if not value >= 0:
        raise ValueError(f"{name} must not be negative, got {value:g}")
