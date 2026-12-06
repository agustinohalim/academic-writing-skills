"""The reviewer comments file: each numbered item (1., 1), 1.2, R1.1, A1, Comment 1:) or bullet is
one comment, labelled with the "Reviewer N" / "Penelaah N" heading above it; continuation lines
join the item, and any heading ends it."""

import re
from typing import NamedTuple

from .response_table import reviewer_label

ITEM_START = re.compile(r"^\s*(?:((?-i:[A-Z])\d+(?:\.\d+)*|R\d+(?:\.\d+)*)[.):]?"
                        r"|(\d+(?:\.\d+)+|\d+(?=[.):]))[.):]?"
                        r"|comment\s+(R?\d+(?:\.\d+)*)\s*:|[-*+•])\s+", re.IGNORECASE)


class ReviewerComment(NamedTuple):
    reviewer: str
    comment_id: str | None
    text: str


def parse_reviewer_comments(lines: list[str]) -> list[ReviewerComment]:
    drafts, reviewer, current_parts = [], "", None
    for line in lines:
        if line.lstrip().startswith("#"):
            reviewer = reviewer_label(line) or reviewer
            current_parts = None
        elif start := item_start(line):
            current_parts = [start[1]]
            drafts.append((reviewer, start[0], current_parts))
        elif line.strip() and current_parts is not None:
            current_parts.append(line.strip())
    return [ReviewerComment(label, comment_id, " ".join(parts))
            for label, comment_id, parts in drafts]


def item_start(line: str) -> tuple[str | None, str] | None:
    match = ITEM_START.match(line)
    if match is None:
        return None
    comment_id = next((group for group in match.groups() if group), None)
    return comment_id, line[match.end():].strip()
