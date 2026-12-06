"""Statistics recheck: recomputed p values, proportions, GRIM, the tail probabilities behind
them, and the rounding-aware reading of a printed number."""

from .grim_check import grim_verdict
from .p_value_check import check_p_values
from .proportion_check import check_proportions
from .reported_number import parse_number, rounds_to
from .tail_probability import two_tailed_r, two_tailed_t, two_tailed_z, upper_chi2, upper_f

__all__ = ["check_p_values", "check_proportions", "grim_verdict", "parse_number", "rounds_to",
           "two_tailed_r", "two_tailed_t", "two_tailed_z", "upper_chi2", "upper_f"]
