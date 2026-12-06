"""The screening-control sections of the screening report: seed studies (known includes) and the
near-miss recheck sample."""

from collections import Counter

from .recheck_sample import STRATUM_ORDER, RecheckSample
from .seeds import (BLOCKING_STATUSES, EXCLUDED_BY_ONE, EXCLUDED_FINALLY, INCLUDED, MISSING,
                    UNRESOLVED, SeedResult)

RECHECK_INSTRUCTION = ("A second reader re-screens these exclusions blind; any include found means the "
                       "exclusion criteria need another look.")
STATUS_TEXT = {
    MISSING: "seed not in the screened set: the search missed it",
    EXCLUDED_FINALLY: "excluded in the final decision",
    EXCLUDED_BY_ONE: "excluded by one screener, included finally (that screener's error rate)",
    INCLUDED: "included",
    UNRESOLVED: "conflict not resolved yet",
}
NO_DECISION = "—"


def seeds_section(results: list[SeedResult] | None) -> str:
    if results is None:
        return ""
    included = sum(result.final == "include" for result in results)
    return "\n".join(["## Seed studies (known includes)", "",
                      f"Seeds: {included} of {len(results)} included in the final set.", "",
                      "| Seed | Note | Screener A | Screener B | Final | Status |",
                      "|---|---|---|---|---|---|", *seed_lines(results)])


def seed_lines(results: list[SeedResult]) -> list[str]:
    lines = []
    for result in results:
        decisions = [decision or NO_DECISION
                     for decision in (result.decision_a, result.decision_b, result.final)]
        blocking = "Blocking: " if result.status in BLOCKING_STATUSES else ""
        lines.append(f"| {result.seed_id} | {result.note} | {' | '.join(decisions)} | "
                     f"{blocking}{STATUS_TEXT[result.status]} |")
    return lines


def recheck_section(sample: RecheckSample | None) -> str:
    if sample is None:
        return ""
    lines = ["## Near-miss recheck sample", "", recheck_count_line(sample)]
    if sample.requested > sample.available:
        lines.append(f"Requested {sample.requested}; only {sample.available} final exclusions "
                     f"exist, so all of them are in the sample.")
    destination = f"Written to {sample.path}." if sample.path else "No --recheck-out file given."
    lines += [destination, "", "| Id | Stratum |", "|---|---|",
              *[f"| {row.record_id} | {row.stratum} |" for row in sample.rows], "",
              RECHECK_INSTRUCTION]
    return "\n".join(lines)


def recheck_count_line(sample: RecheckSample) -> str:
    per_stratum = Counter(row.stratum for row in sample.rows)
    strata = ", ".join(f"{stratum}: {per_stratum[stratum]}" for stratum in STRATUM_ORDER)
    return f"Sampled {len(sample.rows)} of {sample.available} final exclusions ({strata})."
