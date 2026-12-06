"""Runs logged OpenAlex searches for the research-gap record: a keyword search, the forward
citations of a work (cites), or its backward references (refs), with each result marked when it is
already in your library and when OpenAlex flags it as retracted.

A gap claim needs the search behind it: date, database, query, number of hits
(gap-from-limitations.md, section 4). --log appends one Markdown row with exactly those fields to a
search log, and that row is what the gap record cites as "the search". An OpenAlex search is not a
systematic review; write "we found no study that ..., searching OpenAlex on <date>", not "no study
has ...".

Subcommands:
  search "<query>" [--from-year Y] [--to-year Y] [--type article]
  cites <W-id or DOI>      works that cite this one (forward citations)
  refs <W-id or DOI>       works this one cites (backward references)

Common options:
  --limit N              most results to return (default 50)
  --out results.md       Markdown results table (stdout when not given)
  --json results.json    hits and results as JSON
  --log search_log.md    append one row: date, database, command and query, filters, hits, returned,
                         in library (the file is created with a header row when absent)
  --library FILE         .bib, .ris or CSL-JSON .json; a result is "in library" on DOI match, or on
                         normalised title match when the result or the library entry has no DOI
  --cache cache.json     API responses reused between runs; entries older than 90 days are refetched
  --openalex-key KEY     default: environment variable OPENALEX_API_KEY
  --mailto ADDRESS       sent to OpenAlex only when given
  --delay 0.2            seconds between requests

Network etiquette: the User-Agent, retry and delay of research-integrity/scripts/verify_references.py.
No e-mail address is sent unless you pass --mailto. Neither the key nor the e-mail address is ever
written to the cache.

Usage:
    python search_literature.py search "deep learning ECG QT interval" --from-year 2018 --log search_log.md
    python search_literature.py cites 10.1000/example.doi --library refs.bib --out cites.md
    python search_literature.py refs W2741809807 --json refs.json --cache .openalex_cache.json

Exit status: 0 success; 1 network error (message on stderr, nothing written); 2 usage error
(unreadable or malformed library or cache, unsupported library format, an identifier that is
neither a W-id nor a DOI, a work OpenAlex does not know, an output file that cannot be written).
"""

import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from literature_search import (NetworkError, SearchInputError, append_log, build_filter,  # noqa: E402
                               citing_works, configure_network, load_cache, load_library,
                               mark_rows, referenced_works, results_table, save_cache,
                               search_works)
from markdown_output import write_markdown  # noqa: E402

DEFAULT_LIMIT = 50
DEFAULT_DELAY = 0.2
NO_VALUE = "—"


def main(argv=None):
    args = parse_args(argv)
    try:
        run(args)
    except NetworkError as error:
        print(f"OpenAlex request failed: {error}", file=sys.stderr)
        return 1
    except SearchInputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


def run(args):
    configure_network(args.openalex_key, args.mailto, args.delay)
    cache = load_cache(args.cache)
    library = load_library(args.library) if args.library else None
    hits, rows = run_query(args, cache)
    if library is not None:
        rows = mark_rows(rows, library)
    write_outputs(args, rows, hits)
    save_cache(args.cache, cache)
    print(f"{hits} hits in OpenAlex, {len(rows)} returned", file=sys.stderr)


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Logged OpenAlex searches for the research-gap record.")
    commands = parser.add_subparsers(dest="command", required=True)
    common = common_options()
    search = commands.add_parser("search", parents=[common], help="keyword search")
    search.add_argument("subject", metavar="query")
    search.add_argument("--from-year", type=int)
    search.add_argument("--to-year", type=int)
    search.add_argument("--type", dest="work_type", help="OpenAlex work type, e.g. article")
    for name, purpose in (("cites", "works that cite this one"), ("refs", "works this one cites")):
        work = commands.add_parser(name, parents=[common], help=purpose)
        work.add_argument("subject", metavar="identifier", help="OpenAlex W-id or DOI")
        work.set_defaults(from_year=None, to_year=None, work_type=None)
    return parser.parse_args(argv)


def common_options():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help="most results to return")
    common.add_argument("--out", help="Markdown results table (stdout when not given)")
    common.add_argument("--json", help="hits and results as JSON")
    common.add_argument("--log", help="search log to append one row to")
    common.add_argument("--library", help=".bib, .ris or CSL-JSON .json library to mark results against")
    common.add_argument("--cache", help="JSON cache of API responses, reused between runs")
    common.add_argument("--openalex-key", default=os.environ.get("OPENALEX_API_KEY"))
    common.add_argument("--mailto", help="contact e-mail sent to OpenAlex only when given")
    common.add_argument("--delay", type=float, default=DEFAULT_DELAY, help="seconds between requests")
    return common


def run_query(args, cache):
    if args.command == "search":
        return search_works(args.subject, query_filters(args), args.limit, cache)
    if args.command == "cites":
        return citing_works(args.subject, args.limit, cache)
    return referenced_works(args.subject, args.limit, cache)


def query_filters(args):
    return build_filter(args.from_year, args.to_year, args.work_type)


def write_outputs(args, rows, hits):
    try:
        write_markdown(args.out, results_table(rows))
        if args.json:
            write_json(args.json, {"hits": hits, "results": rows})
        if args.log:
            append_log(args.log, log_entry(args, hits, rows))
    except OSError as error:
        raise SearchInputError(f"cannot write output: {error}") from error


def write_json(path, payload):
    with open(path, "w", encoding="utf-8") as json_file:
        json.dump(payload, json_file, ensure_ascii=False, indent=2)


def log_entry(args, hits, rows):
    in_library = sum(row["in_library"] for row in rows) if args.library else NO_VALUE
    return {"date": datetime.date.today().isoformat(), "database": "OpenAlex",
            "command": f'{args.command} "{args.subject}"', "filters": query_filters(args) or NO_VALUE,
            "hits": hits, "returned": len(rows), "in_library": in_library}


if __name__ == "__main__":
    sys.exit(main())
