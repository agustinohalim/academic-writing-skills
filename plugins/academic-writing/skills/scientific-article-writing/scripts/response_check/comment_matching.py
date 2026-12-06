"""Pairs each reviewer comment with a response row, by id when both sides carry one (and the same
reviewer number or letter, when both sides name one), else by the best one-to-one word overlap
(Jaccard on content words >= 0.35). A block heading such as "Reviewer 1 – Comment 3" carries id 3.
A comment left unpaired is a heavy finding: the reviewer's point went unanswered."""

import re

from claim_check import content_words

from .findings import HEAVY, Finding
from .response_table import ResponseRow
from .reviewer_comments import ReviewerComment

MIN_OVERLAP = 0.35
PREVIEW_CHARS = 100
NO_LABEL = "—"
ID_PREFIX = re.compile(r"^(?:comment\s*)?[#r]?\s*")
COMMENT_NUMBER = re.compile(r"\b(?:comment|komentar|point)\s*#?\s*([A-Z]?\d+(?:\.\d+)*)\W*$",
                            re.IGNORECASE)
REVIEWER_NUMBER = re.compile(r"(?:reviewer|penelaah)\s*#?\s*(\d+|(?-i:[A-Z])\b)", re.IGNORECASE)


def unanswered_comments(comments: list[ReviewerComment], rows: list[ResponseRow]) -> list[Finding]:
    without_id_match, unused_rows = match_by_id(comments, rows)
    return [Finding(comment.reviewer or NO_LABEL, comment.comment_id or NO_LABEL,
                    "reviewer comment", HEAVY,
                    f"reviewer comment not answered: {comment.text[:PREVIEW_CHARS]}")
            for comment in match_by_overlap(without_id_match, unused_rows)]


def match_by_id(comments: list[ReviewerComment],
                rows: list[ResponseRow]) -> tuple[list[ReviewerComment], list[ResponseRow]]:
    unused_rows, unmatched = list(rows), []
    for comment in comments:
        partner = next((row for row in unused_rows if same_comment(comment, row)), None)
        if partner is None:
            unmatched.append(comment)
        else:
            unused_rows.remove(partner)
    return unmatched, unused_rows


def match_by_overlap(comments: list[ReviewerComment],
                     rows: list[ResponseRow]) -> list[ReviewerComment]:
    pairs = sorted(((word_overlap(comment.text, row.comment), comment_index, row_index)
                    for comment_index, comment in enumerate(comments)
                    for row_index, row in enumerate(rows)), reverse=True)
    paired_comments, paired_rows = set(), set()
    for overlap, comment_index, row_index in pairs:
        if overlap < MIN_OVERLAP:
            break
        if comment_index not in paired_comments and row_index not in paired_rows:
            paired_comments.add(comment_index)
            paired_rows.add(row_index)
    return [comment for index, comment in enumerate(comments) if index not in paired_comments]


def word_overlap(first: str, second: str) -> float:
    first_words, second_words = content_words(first), content_words(second)
    union = first_words | second_words
    return len(first_words & second_words) / len(union) if union else 0.0


def same_comment(comment: ReviewerComment, row: ResponseRow) -> bool:
    comment_id = comparable_id(comment.comment_id)
    if comment_id is None or comment_id != comparable_id(row.comment_id):
        return False
    numbers = {reviewer_number(comment.reviewer), reviewer_number(row.reviewer)} - {None}
    return len(numbers) <= 1


def comparable_id(comment_id: str | None) -> str | None:
    if comment_id is None:
        return None
    numbered = COMMENT_NUMBER.search(comment_id)
    bare_id = numbered.group(1) if numbered else comment_id
    return ID_PREFIX.sub("", bare_id.strip().lower()).rstrip(".):") or None


def reviewer_number(label: str) -> str | None:
    match = REVIEWER_NUMBER.search(label)
    return match.group(1) if match else None
