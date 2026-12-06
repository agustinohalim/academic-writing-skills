"""Response letters written as one heading per comment (### A1, ## Reviewer 1 – Comment 3) instead
of a table: inside each block, bold labels on their own line (**Comment**, **Komentar**,
**Reviewer comment**; **Response**, **Tanggapan**, **Reply**; optionally **Change**, **Location**,
**Perubahan**, **Lokasi**), with or without a colon, and text either after the label on the same
line or on the lines below it. The heading text is the row id; the last "Reviewer N" / "Reviewer A"
/ "Penelaah N" / "Editor" heading is the reviewer label. Lines starting with ">" are editorial
notes and skipped; a table line ends the block. A heading without a comment label is not a
block. A block with no change label gets change None: its locations come from the response."""

import re
from collections import Counter
from typing import NamedTuple

import verify_references as vr

from .response_table import COLUMN_NAMES, REQUIRED_ROLES, ResponseRow, reviewer_label

EXPECTED_BLOCKS = ("one heading per comment (### A1) with bold **Comment** and **Response** labels "
                   "(Komentar, Tanggapan; optionally **Change** / **Lokasi**)")
LABEL_LINE = re.compile(r"^\*\*([^*]+)\*\*\s*:?\s*(.*)$")
NO_REVIEWER = "—"


class CommentBlock(NamedTuple):
    reviewer: str
    heading: str
    fields: dict[str, list[str]]


class BlockReader:
    def __init__(self) -> None:
        self.blocks: list[CommentBlock] = []
        self.reviewer = NO_REVIEWER
        self.current: CommentBlock | None = None
        self.role: str | None = None

    def read(self, line: str) -> None:
        text = line.strip()
        if text.startswith(">"):
            return
        heading = vr.MD_HEADING.match(text)
        if heading:
            self.open_block(text, heading.group(2))
        elif text.startswith("|"):
            self.current = None
        elif self.current is not None:
            self.add_text(self.current, text)

    def open_block(self, heading_line: str, heading: str) -> None:
        self.reviewer = reviewer_label(heading_line) or self.reviewer
        self.current = CommentBlock(self.reviewer, heading.replace("*", "").strip(), {})
        self.blocks.append(self.current)
        self.role = None

    def add_text(self, block: CommentBlock, text: str) -> None:
        label = LABEL_LINE.match(text)
        role = label_role(label.group(1)) if label else None
        if role is not None:
            self.role = role
            block.fields[role] = [label.group(2)]
        elif self.role is not None and text:
            block.fields[self.role].append(text)


def parse_response_blocks(lines: list[str]) -> list[ResponseRow]:
    reader = BlockReader()
    for line in lines:
        reader.read(line)
    numbers: Counter[str] = Counter()
    rows = []
    for block in [block for block in reader.blocks if "comment" in block.fields]:
        numbers[block.reviewer] += 1
        rows.append(block_row(block, numbers[block.reviewer]))
    return rows


def label_role(label: str) -> str | None:
    name = " ".join(label.strip(" :").lower().split())
    return next((role for role in REQUIRED_ROLES if name in COLUMN_NAMES[role]), None)


def block_row(block: CommentBlock, number: int) -> ResponseRow:
    text = {role: " ".join(part for part in parts if part) for role, parts in block.fields.items()}
    return ResponseRow(block.reviewer, number, block.heading, text["comment"],
                       text.get("response", ""), text.get("change"))
