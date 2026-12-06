"""Checks whether any cited work has been retracted, withdrawn, or flagged with a notice.

A citation can be real, with the right DOI, and still point to a paper that was later retracted.
This script looks up every entry that has a DOI in OpenAlex (is_retracted, fed by the Retraction
Watch database) and in Crossref (notices whose update-to names the cited DOI) and reports one
status per entry:

  retracted   OpenAlex marks it retracted, or a Crossref notice of type retraction, withdrawal
              or removal names it (HEAVY)
  concern     an expression of concern, no retraction
  corrected   correction, erratum, corrigendum or addendum only: cite the corrected version
  clear       none of the above
  no_doi      not checkable online; no title search is attempted, because a fuzzy match could
              attach someone else's retraction
  error       network failure, or a response that could not be read; run again or check by hand

Exit status 1 when any entry is retracted, 2 on usage errors (file not found, no reference-list
heading, empty list, unreadable cache, unwritable output), else 0. A network failure on one entry
marks that entry error and does not stop the run.

Input and network etiquette are those of verify_references.py: the same reference-list heading
rule, the same User-Agent, cache, delay and retry. No e-mail address is sent unless you pass
--mailto; an OpenAlex key can be given with --openalex-key or OPENALEX_API_KEY.

Usage:
    python check_retractions.py naskah.md
    python check_retractions.py naskah.md --out retractions.md --json retractions.json
    python check_retractions.py refs.bib --cache .refcache.json
    python check_retractions.py daftar.txt --all             # the whole file is the list
"""

import argparse
import io
import json
import os
import sys
import urllib.parse
import zipfile
from typing import NamedTuple

import verify_references as vr
from retraction_report import HEAVY, report_md

RETRACTING = ("retraction", "withdrawal", "removal")
CONCERN = ("expression_of_concern",)
CORRECTING = ("correction", "erratum", "corrigendum", "addendum")
CROSSREF_ROWS = "20"
NO_HEADING = ("No reference-list heading found (Daftar Pustaka, Referensi, References, "
              "Bibliography...). Add one, or pass --all if the file holds only the list.")


class Notice(NamedTuple):
    kind: str
    doi: str
    date: str


class RetractionInputError(Exception):
    pass


def openalex_retracted(doi: str, cache: dict) -> bool:
    data = vr._get(f"{vr.OPENALEX}/works/doi:{urllib.parse.quote(doi, safe='/:;()')}", {}, cache)
    return bool((data or {}).get("is_retracted"))


def crossref_notices(doi: str, cache: dict) -> list[Notice]:
    params = {"filter": f"updates:{doi}", "rows": CROSSREF_ROWS}
    data = vr._get(f"{vr.CROSSREF}/works", params, cache)
    items = ((data or {}).get("message") or {}).get("items") or []
    updates = [(item, update) for item in items for update in item.get("update-to") or []
               if update["DOI"].lower() == doi.lower()]
    return [Notice(kind=update["type"].lower().replace("-", "_"), doi=item["DOI"].lower(),
                   date="-".join(f"{part:02d}" for part in update["updated"]["date-parts"][0]))
            for item, update in updates]


def retraction_status(retracted: bool, notices: list[Notice]) -> str:
    kinds = {notice.kind for notice in notices}
    if retracted or kinds.intersection(RETRACTING):
        return "retracted"
    if kinds.intersection(CONCERN):
        return "concern"
    if kinds.intersection(CORRECTING):
        return "corrected"
    return "clear"


def check_entry(entry: dict, cache: dict) -> dict:
    result = dict(entry, status="no_doi", notices=[], note="")
    if not entry["doi"]:
        return result
    try:
        retracted = openalex_retracted(entry["doi"], cache)
        notices = crossref_notices(entry["doi"], cache)
    except vr.NetworkError as error:
        return dict(result, status="error", note=str(error))
    except (KeyError, TypeError, IndexError) as error:
        note = f"unreadable API response ({error!r}); check by hand"
        return dict(result, status="error", note=note)
    result.update(status=retraction_status(retracted, notices),
                  notices=[notice._asdict() for notice in notices])
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check cited works for retractions and notices.")
    parser.add_argument("file")
    parser.add_argument("--all", action="store_true", help="the whole file is the reference list")
    parser.add_argument("--out", help="write the Markdown report here instead of stdout")
    parser.add_argument("--json", help="also write per-entry results as JSON")
    parser.add_argument("--cache", help="JSON cache of API responses, reused between runs")
    parser.add_argument("--mailto", help="e-mail for the Crossref polite pool (sent only if given)")
    parser.add_argument("--openalex-key", default=os.environ.get("OPENALEX_API_KEY"))
    parser.add_argument("--delay", type=float, default=0.3, help="seconds between requests")
    args = parser.parse_args(argv)

    vr.SETTINGS.update(mailto=args.mailto, openalex_key=args.openalex_key, delay=args.delay)
    try:
        results = _check_with_cache(_load_entries(args.file, args.all), args.cache)
        _write_outputs(args, results)
    except RetractionInputError as error:
        print(error, file=sys.stderr)
        return 2
    retracted = sum(result["status"] in HEAVY for result in results)
    print(f"{len(results)} entries; {retracted} retracted", file=sys.stderr)
    return 1 if retracted else 0


def _load_entries(path: str, whole: bool) -> list[dict]:
    if not os.path.isfile(path):
        raise RetractionInputError(f"not found: {path}")
    try:
        entries = vr.load_entries(path, whole)
    except SystemExit as error:
        raise RetractionInputError(NO_HEADING) from error
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        raise RetractionInputError(f"cannot read {path}: {error}") from error
    if not entries:
        raise RetractionInputError("The reference list is empty.")
    return entries


def _check_with_cache(entries: list[dict], cache_path: str | None) -> list[dict]:
    cache = {}
    if cache_path and os.path.isfile(cache_path):
        try:
            with open(cache_path, encoding="utf-8") as handle:
                cache = json.load(handle)
        except (OSError, ValueError) as error:
            raise RetractionInputError(f"cannot read cache {cache_path}: {error}") from error
    if not isinstance(cache, dict):
        raise RetractionInputError(f"cache {cache_path} is not a JSON object; delete it to rebuild")
    results = [dict(check_entry(entry, cache), n=number) for number, entry in enumerate(entries, 1)]
    if cache_path:
        try:
            with open(cache_path, "w", encoding="utf-8") as handle:
                json.dump(cache, handle, ensure_ascii=False)
        except OSError as error:
            raise RetractionInputError(f"cannot write cache {cache_path}: {error}") from error
    return results


def _write_outputs(args: argparse.Namespace, results: list[dict]) -> None:
    report = report_md(args.file, results)
    try:
        if args.out:
            with open(args.out, "w", encoding="utf-8") as handle:
                handle.write(report)
        if args.json:
            with open(args.json, "w", encoding="utf-8") as handle:
                json.dump(results, handle, ensure_ascii=False, indent=2)
    except OSError as error:
        raise RetractionInputError(f"cannot write output: {error}") from error
    if not args.out:
        if isinstance(sys.stdout, io.TextIOWrapper):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print(report)


if __name__ == "__main__":
    sys.exit(main())
