"""The Markdown report of screening_agreement.py, built from one ScreeningSummary."""

from dataclasses import dataclass, field

from .controls_report import recheck_section, seeds_section
from .recheck_sample import RecheckSample
from .seeds import SeedResult

MAYBE_NOTE = ("`maybe` counts as include for these statistics: at the title/abstract stage an unclear "
              "record goes on to full-text review rather than out.")
PABAK_NOTE = ("PABAK is shown because kappa drops when inclusions are rare, even when the screeners "
              "agree on almost every record.")
STATISTICS = (("observed", "Observed agreement Po"), ("expected", "Expected agreement Pe"),
              ("kappa", "Cohen's kappa"), ("pabak", "PABAK = 2·Po − 1"),
              ("prevalence_index", "Prevalence index \\|a − d\\| / n"),
              ("bias_index", "Bias index \\|b − c\\| / n"))
SCREENING_STEPS = (("identified_total", "Identified, total"), ("duplicates_removed", "Duplicates removed"),
                   ("screened", "Screened (title/abstract)"),
                   ("excluded_screening", "Excluded at title/abstract"),
                   ("sought", "Sought for retrieval"), ("not_retrieved", "Not retrieved"),
                   ("assessed", "Assessed for eligibility"))
ELIGIBILITY_STEPS = (("fulltext_excluded_total", "Excluded with reasons, total"), ("included", "Included"))


@dataclass
class ScreeningSummary:
    common: list[str]
    only_in_a: list[str]
    only_in_b: list[str]
    contingency_table: tuple[int, int, int, int]
    agreement: dict[str, float | None]
    conflicts: list[dict[str, str]]
    unresolved: list[str] | None = None
    flow: dict[str, int | dict[str, int]] | None = None
    prisma_errors: list[str] = field(default_factory=list)
    seeds: list[SeedResult] | None = None
    recheck: RecheckSample | None = None


def screening_report(summary):
    sections = [records_section(summary), agreement_section(summary),
                adjudication_section(summary), prisma_section(summary),
                seeds_section(summary.seeds), recheck_section(summary.recheck)]
    return "# Screening agreement (title/abstract)\n\n" + "\n\n".join(filter(None, sections)) + "\n"


def records_section(summary):
    lines = [f"Records in both files: {len(summary.common)}."]
    lines += [f"Error: ids only in screener {screener}'s file ({len(ids)}): {', '.join(ids)}"
              for screener, ids in (("A", summary.only_in_a), ("B", summary.only_in_b)) if ids]
    return "\n\n".join(lines)


def agreement_section(summary):
    both_include, only_a_includes, only_b_includes, both_exclude = summary.contingency_table
    return "\n".join(["## Agreement", "", MAYBE_NOTE, "",
                      "| | B include | B exclude |", "|---|---|---|",
                      f"| A include | a = {both_include} | b = {only_a_includes} |",
                      f"| A exclude | c = {only_b_includes} | d = {both_exclude} |", "",
                      "| Statistic | Value |", "|---|---|", *statistic_lines(summary.agreement), "",
                      PABAK_NOTE])


def statistic_lines(agreement):
    return [f"| {label} | {ratio_text(agreement.get(key))} |" for key, label in STATISTICS]


def ratio_text(value):
    return "undefined" if value is None else f"{value:.2f}"


def adjudication_section(summary):
    heading = f"## Conflicts\n\nConflicts between the screeners: {len(summary.conflicts)}."
    if summary.unresolved is None:
        return (f"{heading} No adjudicated file given: until adjudication, conflicting records are not "
                f"counted as excluded at title/abstract.")
    return f"{heading} Still unresolved after adjudication: {', '.join(summary.unresolved) or 'none'}."


def prisma_section(summary):
    if summary.flow is None:
        return ""
    table = ["## PRISMA 2020 flow", "", "| Step | Records |", "|---|---|", *flow_lines(summary.flow)]
    return "\n".join(table) + "\n\n" + flow_verdict(summary.prisma_errors)


def flow_lines(flow):
    steps = [(f"Identified: {source}", count) for source, count in flow["identified"].items()]
    steps += [(label, flow[key]) for key, label in SCREENING_STEPS]
    steps += [(f"Excluded with reasons: {reason}", count)
              for reason, count in flow["fulltext_excluded"].items()]
    steps += [(label, flow[key]) for key, label in ELIGIBILITY_STEPS]
    return [f"| {label} | {count} |" for label, count in steps]


def flow_verdict(errors):
    if not errors:
        return "Every step adds up."
    return "\n".join(["Mismatches:", *[f"- {error}" for error in errors]])
