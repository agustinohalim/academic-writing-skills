"""PRISMA 2020 flow numbers from the counts file and the final screening decisions, and the checks
that each step adds up: screened = identified - duplicates = screened ids; sought = screened -
excluded at title/abstract; assessed = sought - not retrieved; included = assessed - excluded with
reasons, never negative. A counts file that cannot be read, lacks a key, or holds anything but
whole numbers >= 0 raises ScreeningInputError naming the key."""

import json

from .errors import ScreeningInputError

COUNT_KEYS = ("records_identified", "duplicates_removed", "reports_not_retrieved",
              "fulltext_excluded")
GROUPED_KEYS = ("records_identified", "fulltext_excluded")
NON_NEGATIVE_STEPS = (("sought", "sought for retrieval"), ("assessed", "assessed for eligibility"),
                      ("included", "included"))


def read_prisma_counts(path):
    try:
        with open(path, encoding="utf-8") as counts_file:
            counts = json.load(counts_file)
    except (OSError, ValueError) as error:
        raise ScreeningInputError(f"cannot read PRISMA counts {path}: {error}") from error
    check_counts(path, counts)
    return counts


def check_counts(path, counts):
    if not isinstance(counts, dict):
        raise ScreeningInputError(f"{path}: PRISMA counts must be a JSON object with {', '.join(COUNT_KEYS)}")
    missing = [key for key in COUNT_KEYS if key not in counts]
    if missing:
        raise ScreeningInputError(f"{path}: PRISMA counts lack {', '.join(missing)}")
    malformed = next((key for key in COUNT_KEYS if not is_count_field(key, counts[key])), None)
    if malformed:
        shape = "an object of name: count" if malformed in GROUPED_KEYS else "a count"
        raise ScreeningInputError(f"{path}: {malformed} must be {shape}, whole numbers >= 0")


def is_count_field(key, value):
    if key in GROUPED_KEYS:
        return isinstance(value, dict) and all(is_count(count) for count in value.values())
    return is_count(value)


def is_count(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def build_flow(counts, final):
    identified_total = sum(counts["records_identified"].values())
    screened = identified_total - counts["duplicates_removed"]
    excluded_screening = sum(decision == "exclude" for decision in final.values())
    sought = screened - excluded_screening
    assessed = sought - counts["reports_not_retrieved"]
    fulltext_excluded_total = sum(counts["fulltext_excluded"].values())
    return {"identified": counts["records_identified"], "identified_total": identified_total,
            "duplicates_removed": counts["duplicates_removed"], "screened": screened,
            "excluded_screening": excluded_screening, "sought": sought,
            "not_retrieved": counts["reports_not_retrieved"], "assessed": assessed,
            "fulltext_excluded": counts["fulltext_excluded"],
            "fulltext_excluded_total": fulltext_excluded_total,
            "included": assessed - fulltext_excluded_total}


def check_flow(flow, screened_count):
    errors = []
    if flow["screened"] != screened_count:
        errors.append(f"screened = identified - duplicates = {flow['screened']}, but the screening "
                      f"files hold {screened_count} records")
    errors += [f"{label} is negative ({flow[step]})" for step, label in NON_NEGATIVE_STEPS
               if flow[step] < 0]
    return errors
