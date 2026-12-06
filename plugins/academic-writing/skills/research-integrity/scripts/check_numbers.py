"""Checks that every number the manuscript prints comes from a results file.

Rule 1 of research integrity is "no number without a source". A number edited in the manuscript
after the analysis, or copied from an older run, matches nothing in the current results files.
This script reads the body (before References; headings, blockquotes and HTML comments
excluded, table rows included) and looks up each number among the values of the results files:

  exact      the same value after normalising the sign (-0.05 and −0.05)
  rounded    a results value that rounds to the printed decimals (0.8912 for 0.89)
  percent    the same quantity as a percentage and a proportion (81% and 0.8123; 0.81 and 81.2%)

Not checked: standalone years 1900-2099, integers up to --min-integer (default 10; a percentage
is always checked), citation brackets, cross-references (Table 2, Fig. 3, Section 4.1, §4.1,
Eq. (2), S5), DOIs, URLs, version strings, dates, code in backticks, and identifiers such as
ResNet50 or CO2. Put <!-- numbers: ignore --> on the line before a paragraph, or inside it,
to skip that paragraph.

Results files: each --results path is a file, or a folder whose .md, .txt, .csv, .json and .tsv
files are read (not recursive). A decimal comma (0,89) is accepted.

An unsourced number is HEAVY in the Abstract, in a table, or under a heading containing
"Results"; light elsewhere, where design facts and numbers from the literature live. The report
goes to stdout, or to --out with a one-line summary on stderr.

Usage:
    python check_numbers.py naskah.md --results Hasil_X_1.md Hasil_X_2.md results/
    python check_numbers.py naskah.md --results results/ --min-integer 20
    python check_numbers.py naskah.md --results results/ --out numbers.md --json numbers.json

Exit status 1 when any unsourced number is HEAVY, 2 on usage errors (manuscript not found, no
results file found, a results file that cannot be read, an output that cannot be written), with
one line on stderr; else 0.
"""

import argparse
import io
import json
import os
import sys

import number_provenance

DEFAULT_MIN_INTEGER = 10


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        return _check(args)
    except number_provenance.NumberInputError as error:
        print(error, file=sys.stderr)
        return 2


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check every number against the results files.")
    parser.add_argument("manuscript")
    parser.add_argument("--results", nargs="+", required=True, metavar="PATH",
                        help="results files, or folders of .md/.txt/.csv/.json/.tsv files")
    parser.add_argument("--min-integer", type=int, default=DEFAULT_MIN_INTEGER,
                        help=f"skip integers up to this value (default {DEFAULT_MIN_INTEGER})")
    parser.add_argument("--out", help="write the Markdown report here instead of stdout")
    parser.add_argument("--json", dest="json_path", help="also write the findings as JSON")
    return parser.parse_args(argv)


def _check(args: argparse.Namespace) -> int:
    if not os.path.isfile(args.manuscript):
        raise number_provenance.NumberInputError(f"not found: {args.manuscript}")
    results = number_provenance.load_result_values(args.results)
    check = number_provenance.find_unsourced(args.manuscript, results, args.min_integer)
    report = number_provenance.report_md(args.manuscript, check, results)
    findings = number_provenance.findings_json(args.manuscript, check, results)
    _emit(args, report, findings)
    return 1 if findings["summary"]["unsourced_heavy"] else 0


def _emit(args: argparse.Namespace, report: str, findings: dict) -> None:
    if args.out:
        _write(args.out, report)
        print(_summary_line(findings["summary"], args.out), file=sys.stderr)
    else:
        print(report, end="")
    if args.json_path:
        _write(args.json_path, json.dumps(findings, ensure_ascii=False, indent=1) + "\n")


def _summary_line(summary: dict[str, int], out: str) -> str:
    return (f"{summary['checked']} numbers checked; unsourced: {summary['unsourced_heavy']} "
            f"HEAVY, {summary['unsourced_light']} light; report: {out}")


def _write(path: str, text: str) -> None:
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
    except OSError as error:
        raise number_provenance.NumberInputError(f"cannot write {path}: {error}") from error


if __name__ == "__main__":
    sys.exit(main())
