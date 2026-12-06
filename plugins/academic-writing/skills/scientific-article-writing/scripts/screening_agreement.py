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
  --seeds FILE         CSV id[,note] of seed studies known to belong in the review: each seed's
                       decision by A, B, and finally; a seed missing from the screened set or
                       excluded finally blocks
  --recheck-sample N   draw N final exclusions (adjudicated exclusions first, then near misses,
                       then the rest) for a blind second reading; no effect on the exit status
  --recheck-seed S     seed of the deterministic sample (default 1)
  --recheck-out FILE   write the sample as CSV id,screener_a,screener_b,final,reason_a,reason_b,
                       recheck_decision (last column empty for the second reader)
  --out FILE           write the Markdown report here instead of stdout

Usage:
    python screening_agreement.py screenerA.csv screenerB.csv
    python screening_agreement.py screenerA.csv screenerB.csv --conflicts conflicts.csv
    python screening_agreement.py a.csv b.csv --adjudicated adj.csv --prisma counts.json --out report.md
    python screening_agreement.py a.csv b.csv --adjudicated adj.csv --seeds seeds.csv
    python screening_agreement.py a.csv b.csv --adjudicated adj.csv --recheck-sample 20 --recheck-out recheck.csv

Exit status: 0 clean; 1 ids missing from one file, unresolved conflicts when --adjudicated is given,
PRISMA numbers that do not add up, or a seed study missing from the screened set or excluded in the
final decision; 2 usage error, one line on stderr naming the file (and the line or key): unreadable
file, bad header, unknown decision value, an id repeated within one file, PRISMA counts with a
missing key or a value that is not a whole number >= 0, a seed file that is empty or repeats an id,
a negative --recheck-sample, an output file that cannot be written.
"""

import argparse
import os
import sys
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from markdown_output import write_markdown  # noqa: E402
from screening import (DEFAULT_RECHECK_SEED, ScreeningInputError, ScreeningSummary,  # noqa: E402
                       agreement_stats, blocking_seeds, build_flow, check_flow, contingency,
                       draw_recheck_sample, final_decisions, find_conflicts, match_screeners,
                       read_adjudicated, read_decisions, read_prisma_counts, read_reasons,
                       read_seeds, screening_report, seed_results, write_conflicts,
                       write_recheck_csv)


def main(argv=None):
    args = parse_args(argv)
    try:
        return run(args)
    except ScreeningInputError as error:
        sys.stderr.write(f"error: {error}\n")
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
    parser.add_argument("--seeds", help="CSV id[,note] of seed studies known to belong in the review")
    parser.add_argument("--recheck-sample", type=int, help="final exclusions to draw for a blind recheck")
    parser.add_argument("--recheck-seed", type=int, default=DEFAULT_RECHECK_SEED,
                        help="seed of the recheck sample (default 1)")
    parser.add_argument("--recheck-out", help="write the recheck sample here as CSV")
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
                            flow=flow, prisma_errors=prisma_errors,
                            seeds=seed_check(args.seeds, decisions_a, decisions_b, final),
                            recheck=recheck_result(args, paired, final))


def prisma_result(path, final, screened_count):
    if path is None:
        return None, []
    flow = build_flow(read_prisma_counts(path), final)
    return flow, check_flow(flow, screened_count)


def seed_check(path, decisions_a, decisions_b, final):
    if path is None:
        return None
    return seed_results(read_seeds(path), decisions_a, decisions_b, final)


def recheck_result(args, paired, final):
    if args.recheck_sample is None:
        return None
    if args.recheck_sample < 0:
        raise ScreeningInputError(f"--recheck-sample must be 0 or more, not {args.recheck_sample}")
    sample = draw_recheck_sample(paired, final, args.recheck_sample, args.recheck_seed)
    return replace(sample, path=args.recheck_out)


def write_outputs(args, summary):
    recheck = summary.recheck if summary.recheck and summary.recheck.path else None
    reasons = (read_reasons(args.screener_a), read_reasons(args.screener_b)) if recheck else None
    try:
        if args.conflicts:
            write_conflicts(args.conflicts, summary.conflicts)
        if recheck:
            write_recheck_csv(recheck.path, recheck, *reasons)
        write_markdown(args.out, screening_report(summary))
    except OSError as error:
        raise ScreeningInputError(f"cannot write output: {error}") from error


def exit_status(summary):
    blocking = (summary.only_in_a or summary.only_in_b or summary.unresolved or summary.prisma_errors
                or blocking_seeds(summary.seeds))
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
