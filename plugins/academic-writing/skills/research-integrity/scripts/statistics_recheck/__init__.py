"""Statistics recheck: recomputed p values, proportions, GRIM, and the tail probabilities behind
them."""

from .grim_check import grim_verdict
from .p_value_check import check_p_values
from .proportion_check import check_proportions
from .tail_probability import two_tailed_r, two_tailed_t, two_tailed_z, upper_chi2, upper_f

__all__ = ["check_p_values", "check_proportions", "grim_verdict", "two_tailed_r", "two_tailed_t",
           "two_tailed_z", "upper_chi2", "upper_f"]
