"""Measures agreement between two independent screeners at the title/abstract stage, lists their
conflicts for an adjudicator, and checks that the PRISMA 2020 flow numbers add up.

Input: one CSV per screener with header id,decision[,reason]. Decisions are include, exclude or
maybe (case-insensitive; yes and no are accepted as include and exclude). For the agreement
statistics maybe counts as include, the conservative choice at the title/abstract stage, and the
report says so.

The report gives the records in both files and the ids present in only one; the 2x2
include/exclude table; observed agreement Po; Cohen's kappa; PABAK (2*Po - 1) with the prevalence
index |a - d| / n and the bias index |b - c| / n. PABAK is shown because kappa drops when
inclusions are rare, even when the screeners agree on almost every record.

Options:
  --conflicts FILE     write every disagreement as CSV id,screener_a,screener_b,adjudicated
                       (last column empty) for the adjudicator
  --adjudicated FILE   CSV id,decision; final decision = the agreed one or the adjudicated one;
                       conflicts still unresolved are listed
  --prisma FILE        JSON {"records_identified": {"<source>": n}, "duplicates_removed": n,
                       "reports_not_retrieved": n, "fulltext_excluded": {"<reason>": n}}: print
                       the PRISMA 2020 flow and check that every step adds up
  --out FILE           write the Markdown report here instead of stdout

Usage:
    python screening_agreement.py screenerA.csv screenerB.csv
    python screening_agreement.py screenerA.csv screenerB.csv --conflicts conflicts.csv
    python screening_agreement.py a.csv b.csv --adjudicated adj.csv --prisma counts.json --out report.md

Exit status: 0 clean; 1 ids missing from one file, unresolved conflicts when --adjudicated is given,
or PRISMA numbers that do not add up; 2 usage error, one line on stderr naming the file (and the
line or key): unreadable file, bad header, unknown decision value, an id repeated within one file,
PRISMA counts with a missing key or a value that is not a whole number >= 0, an output file that
cannot be written.
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from markdown_output import write_markdown  # noqa: E402
from screening import (ScreeningInputError, ScreeningSummary, agreement_stats, build_flow,  # noqa: E402
                       check_flow, contingency, final_decisions, find_conflicts, match_screeners,
                       read_adjudicated, read_decisions, read_prisma_counts, screening_report,
                       write_conflicts)


def main(argv=None):
    args = parse_args(argv)
    try:
        return run(args)
    except ScreeningInputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


def run(args):
    summary = summarize(args)
    write_outputs(args, summary)
    return exit_status(summary)


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Agreement between two title/abstract screeners.")
    parser.add_argument("screener_a", help="CSV id,decision[,reason] of screener A")
    parser.add_argument("screener_b", help="CSV id,decision[,reason] of screener B")
    parser.add_argument("--conflicts", help="write every disagreement here as CSV for the adjudicator")
    parser.add_argument("--adjudicated", help="CSV id,decision with the adjudicator's rulings")
    parser.add_argument("--prisma", help="JSON counts for the PRISMA 2020 flow")
    parser.add_argument("--out", help="write the Markdown report here instead of stdout")
    return parser.parse_args(argv)


def summarize(args):
    decisions_a, decisions_b = read_decisions(args.screener_a), read_decisions(args.screener_b)
    paired, only_in_a, only_in_b = match_screeners(decisions_a, decisions_b)
    adjudicated = read_adjudicated(args.adjudicated) if args.adjudicated else None
    final, unresolved = final_decisions(paired, adjudicated)
    screened_count = len(decisions_a.keys() | decisions_b.keys())
    flow, prisma_errors = prisma_result(args.prisma, final, screened_count)
    table = contingency(paired)
    return ScreeningSummary(common=sorted(paired), only_in_a=only_in_a, only_in_b=only_in_b,
                            contingency_table=table, agreement=agreement_stats(table),
                            conflicts=find_conflicts(paired),
                            unresolved=unresolved if adjudicated is not None else None,
                            flow=flow, prisma_errors=prisma_errors)


def prisma_result(path, final, screened_count):
    if path is None:
        return None, []
    flow = build_flow(read_prisma_counts(path), final)
    return flow, check_flow(flow, screened_count)


def write_outputs(args, summary):
    try:
        if args.conflicts:
            write_conflicts(args.conflicts, summary.conflicts)
        write_markdown(args.out, screening_report(summary))
    except OSError as error:
        raise ScreeningInputError(f"cannot write output: {error}") from error


def exit_status(summary):
    blocking = summary.only_in_a or summary.only_in_b or summary.unresolved or summary.prisma_errors
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
