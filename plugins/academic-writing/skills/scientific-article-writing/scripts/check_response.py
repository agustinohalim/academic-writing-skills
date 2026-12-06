"""Checks a response-to-reviewers letter against the revision it describes: every comment has a
response, every claimed change names where it is, and what it names really changed between the
original and the revised manuscript.

Response letter: Markdown with one table per reviewer (a "Reviewer N" / "Penelaah N" heading above
it is the reviewer label). The header row names a comment column (comment, reviewer comment,
concern, point, komentar, komentar penelaah), a response column (response, reply, our response,
author response, tanggapan, jawaban), a change column (change, changes, revision, location, where,
change made, perubahan, lokasi), and optionally an id column (#, no, id, nomor), in any order.

Or, in the same file or instead, comment blocks: one heading per comment, its text the row id
(A1, Reviewer 1 – Comment 3), under optional reviewer headings (Reviewer A, Penelaah 1, Editor),
with bold labels on their own line: **Comment** / **Komentar** / **Reviewer comment**, then
**Response** / **Tanggapan** / **Reply**, optionally **Change** / **Location** / **Perubahan** /
**Lokasi** ("**Comment:** text" on one line also works). Lines starting with ">" are skipped.

Per row: an empty response (or a block with no response label) is heavy. The change cell names a
location (L123, line 123, lines 120-125, ll. 120-125, baris 120; §3.2, Section 3.2, a heading name;
a quoted passage; a paragraph anchor such as 'the paragraph headed "..."'; a figure or table) or
says no change. A block without a change label is checked on its response text instead. A response
that claims a revision with no location is heavy ("the revised manuscript" is not such a claim);
any other missing location is light. Line numbers refer to new.md: a cited line with no changed
line within two lines, or past the end of the file, is heavy. A quoted passage (8+ characters) not
in new.md, or already in old.md unchanged, is heavy; a paragraph anchor not in new.md, or whose
paragraph has no changed line, is heavy. A cited section missing from new.md is light; one present
with no changed line inside it is heavy. In a block read from its response, a heading name merely
mentioned in the prose that did not change is light, and when the response states no change at all
every location finding is light: the text points at what is already there.

With --comments, each reviewer comment (numbered item 1., 1), R1.1, Comment 1:, or a bullet,
optionally under "Reviewer N" headings) is paired with a response row by id, else by word overlap
(Jaccard on content words >= 0.35, one-to-one). A comment left unpaired is heavy.

Usage:
    python check_response.py response.md --old old.md --new new.md
    python check_response.py response.md --old old.md --new new.md --comments reviewer_comments.md
    python check_response.py response.md --old old.md --new new.md --out report.md

Exit status: 0 clean (light findings only); 1 heavy findings; 2 usage error, one line on stderr: a
file that cannot be read, a response letter with neither a response table nor a comment block
(the message names both accepted formats), an output file that cannot be written.
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from markdown_output import write_markdown  # noqa: E402
from response_check import (EXPECTED_BLOCKS, EXPECTED_HEADERS, HEAVY,  # noqa: E402
                            ResponseInputError, build_revision, check_rows, parse_response_blocks,
                            parse_response_tables, parse_reviewer_comments, response_report,
                            unanswered_comments)


def main(argv=None):
    args = parse_args(argv)
    try:
        return run(args)
    except ResponseInputError as error:
        sys.stderr.write(f"error: {error}\n")
        return 2


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Check a response letter against the revision.")
    parser.add_argument("response", help="Markdown response letter: tables or comment blocks")
    parser.add_argument("--old", required=True, help="the manuscript as first submitted")
    parser.add_argument("--new", required=True, help="the revision; cited line numbers refer to it")
    parser.add_argument("--comments", help="Markdown file of reviewer comments, one item each")
    parser.add_argument("--out", help="write the Markdown report here instead of stdout")
    return parser.parse_args(argv)


def run(args):
    rows = read_response_rows(args.response)
    revision = build_revision(read_lines(args.old), read_lines(args.new))
    comments = parse_reviewer_comments(read_lines(args.comments)) if args.comments else None
    findings = check_rows(rows, revision) + unanswered_comments(comments or [], rows)
    comment_count = None if comments is None else len(comments)
    write_report(args.out, response_report(findings, len(rows), comment_count))
    return exit_status(findings)


def read_response_rows(path):
    lines = read_lines(path)
    rows = parse_response_tables(lines) + parse_response_blocks(lines)
    if not rows:
        raise ResponseInputError(f"{path}: no response table or comment block found; expected "
                                 f"either {EXPECTED_HEADERS}, or {EXPECTED_BLOCKS}")
    return rows


def read_lines(path):
    try:
        with open(path, encoding="utf-8-sig") as text_file:
            return text_file.read().splitlines()
    except (OSError, UnicodeDecodeError) as error:
        raise ResponseInputError(f"cannot read {path}: {error}") from error


def write_report(path, markdown):
    try:
        write_markdown(path, markdown)
    except OSError as error:
        raise ResponseInputError(f"cannot write the report: {error}") from error


def exit_status(findings):
    return 1 if any(finding.weight == HEAVY for finding in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
