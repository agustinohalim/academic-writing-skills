"""Claim-to-source check: citing sentences paired with passages from the cited sources, and the
verdict report. Usage failures raise ClaimInputError."""

from .collect_claims import collect_claims
from .errors import ClaimInputError
from .verdict_report import heavy_items, invalid_verdicts, report_md
from .worksheet import load_claims, write_worksheet

__all__ = ["ClaimInputError", "collect_claims", "heavy_items", "invalid_verdicts", "load_claims",
           "report_md", "write_worksheet"]
