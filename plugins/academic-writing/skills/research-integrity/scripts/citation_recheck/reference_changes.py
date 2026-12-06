"""Reference entries of two versions compared. An entry is keyed by its DOI, else by the
normalised first-author surname, year, and title prefix; it is new when its key is absent from
the old list, changed when the old entry with the same key has different normalised text, and
removed when its key is absent from the new list. new and changed hold indexes into the new
list, removed holds the old entries. Blockquote lines in the list are editorial notes, not
entries. read_references raises RecheckInputError for a manuscript
that cannot be read (including a .bib that is not UTF-8 and a .docx that is not a Word file) or
has no reference-list heading, naming the file."""

import xml.etree.ElementTree as ET
import zipfile
from typing import NamedTuple

import verify_references as vr

from .errors import RecheckInputError

TITLE_PREFIX = 40
NO_HEADING = "no reference-list heading found (References, Daftar Pustaka, Bibliography...)"
UNREADABLE = (OSError, ValueError, KeyError, zipfile.BadZipFile, ET.ParseError)


class ReferenceChanges(NamedTuple):
    new: list[int]
    changed: list[int]
    removed: list[dict]


def read_references(path: str) -> list[dict]:
    try:
        entries = vr.load_entries(path, whole=False)
        return [entry for entry in entries if not entry["text"].startswith(">")]
    except SystemExit as error:
        raise RecheckInputError(f"{path}: {NO_HEADING}") from error
    except UNREADABLE as error:
        raise RecheckInputError(f"cannot read {path}: {error}") from error


def compare_references(old: list[dict], new: list[dict]) -> ReferenceChanges:
    old_by_key = {_entry_key(entry): entry for entry in old}
    new_keys = {_entry_key(entry) for entry in new}
    added = [index for index, entry in enumerate(new) if _entry_key(entry) not in old_by_key]
    edited = [index for index, entry in enumerate(new) if _is_edited(entry, old_by_key)]
    removed = [entry for entry in old if _entry_key(entry) not in new_keys]
    return ReferenceChanges(added, edited, removed)


def _is_edited(entry: dict, old_by_key: dict[str, dict]) -> bool:
    old_entry = old_by_key.get(_entry_key(entry))
    return old_entry is not None and vr.norm(old_entry["text"]) != vr.norm(entry["text"])


def _entry_key(entry: dict) -> str:
    if entry["doi"]:
        return f"doi:{entry['doi'].lower()}"
    title = vr.norm(entry["title"])[:TITLE_PREFIX]
    return f"{vr.norm(entry['author'])}|{entry['year']}|{title}"
