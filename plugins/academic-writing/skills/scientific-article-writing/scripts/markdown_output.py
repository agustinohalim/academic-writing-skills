"""Writes a Markdown report to a file, or to stdout as UTF-8 when no path is given. Shared by
search_literature.py and screening_agreement.py; a failed write raises OSError for the caller to
translate."""

import sys


def write_markdown(path, markdown):
    if path:
        with open(path, "w", encoding="utf-8") as markdown_file:
            markdown_file.write(markdown)
        return
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(markdown)
