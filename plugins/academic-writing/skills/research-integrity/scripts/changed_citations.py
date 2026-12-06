"""Reduces a revised manuscript to what needs its citations re-checked.

After a revision, re-running every reference check on the whole manuscript repeats work already
done and buries the few entries that changed. This script compares the reference lists of the
old and new versions and writes a reduced manuscript holding only:

  - the entries that are new, or whose normalised text changed (key: DOI, else first-author
    surname, year, and title prefix); removed entries are named in the summary only;
  - the body paragraphs of the new version that cite a new or changed entry, or whose text
    changed and that cite anything;
  - a References section with every entry those paragraphs cite plus every new or changed
    entry, in the original order and text; a numbered list keeps its numbers.

verify_references.py, check_retractions.py, and check_claims.py build then run on the reduced
file unchanged; the summary prints the three commands.

Usage:
    python changed_citations.py old.md new.md --out recheck.md
    python changed_citations.py old.md new.md --out recheck.md --json changed.json

The JSON is {"new": [...], "changed": [...], "removed": [...], "kept_lines": [...]}: each entry
as {"author", "year", "doi", "text"}, and the first line of each kept paragraph in new.md.

Exit status 0 on success, since this is a preparation step; 2 on usage errors (a manuscript not
found or unreadable, no reference-list heading in either file, an output that cannot be
written), with one line on stderr naming the file.
"""

import argparse
import io
import json
import os
import sys

import citation_recheck

RECHECK_COMMANDS = ("python verify_references.py {out}", "python check_retractions.py {out}",
                    "python check_claims.py build {out} --sources <folder> --out <claims folder>")
ENTRY_FIELDS = ("author", "year", "doi", "text")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Reduce a revision to the citations to re-check.")
    parser.add_argument("old", help="the manuscript before the revision")
    parser.add_argument("new", help="the revised manuscript")
    parser.add_argument("--out", required=True, help="the reduced manuscript to write")
    parser.add_argument("--json", dest="json_path", help="also write the changes as JSON")
    args = parser.parse_args(argv)

    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        return prepare(args.old, args.new, args.out, args.json_path)
    except citation_recheck.RecheckInputError as error:
        print(error, file=sys.stderr)
        return 2


def prepare(old: str, new: str, out: str, json_path: str | None) -> int:
    _check_exists((old, new))
    new_entries = citation_recheck.read_references(new)
    changes = citation_recheck.compare_references(citation_recheck.read_references(old),
                                                  new_entries)
    rechecked = set(changes.new) | set(changes.changed)
    new_lines = _read_lines(new)
    kept = citation_recheck.kept_paragraphs(new_lines, _read_lines(old), new_entries, rechecked)
    _write(out, citation_recheck.recheck_markdown(kept, new_lines, new_entries, rechecked))
    groups = _entry_groups(changes, new_entries)
    if json_path:
        changes_json = _changes_json(groups, kept)
        _write(json_path, json.dumps(changes_json, ensure_ascii=False, indent=1) + "\n")
    print(_summary(groups, kept, out))
    return 0


def _check_exists(paths: tuple[str, ...]) -> None:
    for path in paths:
        if not os.path.isfile(path):
            raise citation_recheck.RecheckInputError(f"not found: {path}")


def _read_lines(path: str) -> list[str]:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read().splitlines()
    except OSError as error:
        raise citation_recheck.RecheckInputError(f"cannot read {path}: {error}") from error


def _entry_groups(changes: citation_recheck.ReferenceChanges,
                  entries: list[dict]) -> dict[str, list[dict]]:
    return {"new": [entries[index] for index in changes.new],
            "changed": [entries[index] for index in changes.changed],
            "removed": changes.removed}


def _changes_json(groups: dict[str, list[dict]],
                  kept: list[citation_recheck.KeptParagraph]) -> dict:
    records = {name: [{field: entry[field] for field in ENTRY_FIELDS} for entry in group]
               for name, group in groups.items()}
    return {**records, "kept_lines": [paragraph.lines[0].number for paragraph in kept]}


def _summary(groups: dict[str, list[dict]], kept: list[citation_recheck.KeptParagraph],
             out: str) -> str:
    counts = ", ".join(f"{len(group)} {name}" for name, group in groups.items())
    lines = [f"Reference entries: {counts}"]
    lines += [f"  {name}: " + "; ".join(_entry_label(entry) for entry in group)
              for name, group in groups.items() if group]
    lines += [f"Kept paragraphs: {len(kept)}", f"Wrote: {out}", "", "Re-check the reduced file:"]
    return "\n".join(lines + [f"  {command.format(out=out)}" for command in RECHECK_COMMANDS])


def _entry_label(entry: dict) -> str:
    return f"{entry['author'] or '?'} {entry['year'] or 'n.d.'}"


def _write(path: str, text: str) -> None:
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
    except OSError as error:
        raise citation_recheck.RecheckInputError(f"cannot write {path}: {error}") from error


if __name__ == "__main__":
    sys.exit(main())
