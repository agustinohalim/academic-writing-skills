"""Response-letter check behind check_response.py: the response tables and comment blocks, the
reviewer comments, the revision (changed lines and sections of new.md), the per-row checks,
comment matching, and the report."""

import os
import sys

SKILLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, os.path.join(SKILLS, "research-integrity", "scripts"))
sys.path.insert(0, os.path.join(SKILLS, "manuscript-review", "scripts"))

from .comment_matching import unanswered_comments  # noqa: E402
from .errors import ResponseInputError  # noqa: E402
from .findings import HEAVY, LIGHT, Finding  # noqa: E402
from .response_blocks import EXPECTED_BLOCKS, parse_response_blocks  # noqa: E402
from .response_report import response_report  # noqa: E402
from .response_table import EXPECTED_HEADERS, ResponseRow, parse_response_tables  # noqa: E402
from .reviewer_comments import ReviewerComment, parse_reviewer_comments  # noqa: E402
from .revision import Revision, build_revision  # noqa: E402
from .row_checks import check_rows  # noqa: E402

__all__ = ["EXPECTED_BLOCKS", "EXPECTED_HEADERS", "HEAVY", "LIGHT", "Finding", "ResponseInputError",
           "ResponseRow", "Revision", "ReviewerComment", "build_revision", "check_rows",
           "parse_response_blocks", "parse_response_tables", "parse_reviewer_comments",
           "response_report", "unanswered_comments"]
