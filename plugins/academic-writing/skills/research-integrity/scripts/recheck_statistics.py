"""Recomputes the statistics a manuscript reports and flags the ones that cannot be right.

Three checks, in the spirit of statcheck and GRIM:

  1. test statistics with a p value on the same line: t(df) = x, F(df1, df2) = x, chi2(df) = x
     (also χ²(df), χ2(df), X2(df), optionally with ", N = n"), z = x, r(df) = x, followed within
     40 characters by p = y, p < y or p > y (also ≤, ≥). The p value is recomputed (two-tailed
     for t, z, r; upper tail for F and chi-square) over the rounding interval of the reported
     statistic. Inconsistent is HEAVY; a decision error (the two p values fall on different
     sides of 0.05) is named in the message; a statistic no distribution allows (zero degrees of
     freedom, |r| of 1 or more) is HEAVY as impossible;
  2. proportions: "A of B" or "A/B" followed by a reported fraction or percentage that 100·A/B
     does not round to (HEAVY);
  3. GRIM, on request: whether a mean of integer-valued data is possible for a sample size.

The body excludes the reference list, blockquotes, headings, and HTML comments. find_issues()
returns (heavy, light) lists of (line, message), the shape of check_manuscript_en.temukan, so
manuscript-review's prepare_review.py merges them into machine.json. It raises OSError when the
manuscript cannot be read.

Usage:
    python recheck_statistics.py naskah.md
    python recheck_statistics.py naskah.md --json
    python recheck_statistics.py --grim 3.45 20          # mean, N
    python recheck_statistics.py --grim 3.45 20 5        # mean, N, items per score

Exit status 1 when any finding is HEAVY (or the GRIM mean is inconsistent), 2 on usage errors
(no manuscript and no --grim, a manuscript that is not found, --grim values that are not a mean
followed by whole numbers of at least 1), else 0.
"""

import argparse
import io
import json
import os
import sys

import statistics_recheck
from manuscript_body import body_lines

WEIGHT_LABEL = {"heavy": "HEAVY", "light": "light"}
GRIM_COUNTS = (2, 3)


def find_issues(path: str) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    with open(path, encoding="utf-8", errors="replace") as handle:
        lines = handle.read().splitlines()
    heavy = [(line.number, message) for line in body_lines(lines) if line.text
             for message in statistics_recheck.check_p_values(line.text)
             + statistics_recheck.check_proportions(line.text)]
    return sorted(heavy), []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Recompute reported p values, proportions, GRIM.")
    parser.add_argument("manuscript", nargs="?")
    parser.add_argument("--json", action="store_true", help="print findings as JSON")
    parser.add_argument("--grim", nargs="+", metavar="MEAN N [ITEMS]",
                        help="test one mean: MEAN N, or MEAN N ITEMS")
    args = parser.parse_args(argv)

    if not args.grim and not args.manuscript:
        parser.error("give a manuscript, or --grim MEAN N [ITEMS]")
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if args.grim:
        try:
            return _report_grim(args.grim)
        except ValueError as error:
            parser.error(f"--grim MEAN N [ITEMS]: {error}")
    if not os.path.isfile(args.manuscript):
        print(f"not found: {args.manuscript}", file=sys.stderr)
        return 2
    heavy, light = find_issues(args.manuscript)
    findings = _as_records(heavy, light)
    print(json.dumps(findings, ensure_ascii=False, indent=1) if args.json
          else _plain_text(args.manuscript, findings))
    return 1 if heavy else 0


def _report_grim(values: list[str]) -> int:
    if len(values) not in GRIM_COUNTS:
        raise ValueError(f"expected 2 or 3 values, got {len(values)}")
    mean, n, *rest = values
    items = int(rest[0]) if rest else 1
    verdict = statistics_recheck.grim_verdict(mean, int(n), items)
    print(f"GRIM: mean {mean}, N = {n}, items per score = {items}: {verdict}")
    return 1 if verdict == "inconsistent" else 0


def _as_records(heavy: list[tuple[int, str]], light: list[tuple[int, str]]) -> list[dict]:
    return [{"line": number, "weight": weight, "message": message}
            for weight, found in (("heavy", heavy), ("light", light))
            for number, message in found]


def _plain_text(path: str, findings: list[dict]) -> str:
    heavy = sum(finding["weight"] == "heavy" for finding in findings)
    lines = [f"\n== {path}: {heavy} heavy, {len(findings) - heavy} light"]
    lines += [f"  {WEIGHT_LABEL[finding['weight']]}  L{finding['line']}: {finding['message']}"
              for finding in findings]
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
