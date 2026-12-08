"""Number provenance: every number the manuscript prints, matched against the values in the
results files, with a weight per unsourced number and the report. Usage failures raise
NumberInputError. The printed-number reader is public too, for other skills' checkers."""

from .errors import NumberInputError
from .manuscript_numbers import PrintedNumber, plain_digits, printed_numbers
from .provenance_report import findings_json, report_md
from .result_values import ResultValues, load_result_values
from .unsourced_numbers import Finding, ManuscriptCheck, find_unsourced

__all__ = ["Finding", "ManuscriptCheck", "NumberInputError", "PrintedNumber", "ResultValues",
           "find_unsourced", "findings_json", "load_result_values", "plain_digits",
           "printed_numbers", "report_md"]
