"""OpenAlex literature search behind search_literature.py: the cached client, the three work
queries, library marking, and the Markdown results and search log."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "..", "..", "research-integrity", "scripts"))
from verify_references import NetworkError  # noqa: E402

from .errors import SearchInputError  # noqa: E402
from .library_marking import load_library, mark_rows  # noqa: E402
from .openalex_client import configure_network, load_cache, save_cache  # noqa: E402
from .results_report import append_log, results_table  # noqa: E402
from .work_queries import build_filter, citing_works, referenced_works, search_works  # noqa: E402

__all__ = ["NetworkError", "SearchInputError", "append_log", "build_filter", "citing_works",
           "configure_network", "load_cache", "load_library", "mark_rows", "referenced_works",
           "results_table", "save_cache", "search_works"]
