"""Seed studies: records known to belong in the review, read from a CSV with header id or id,note.
Each seed gets the decision of screener A, screener B, and the final decision. A seed missing from
the screened set (the search missed it) or excluded in the final decision blocks; a seed excluded
by one screener but included finally is a light note on that screener's error rate."""

from typing import NamedTuple

from .decision_files import text_column_by_id
from .errors import ScreeningInputError

SEED_HEADERS = (["id"], ["id", "note"])
NOTE_COLUMN = 1
MISSING, EXCLUDED_FINALLY, EXCLUDED_BY_ONE, INCLUDED, UNRESOLVED = (
    "missing", "excluded_finally", "excluded_by_one", "included", "unresolved")
BLOCKING_STATUSES = frozenset({MISSING, EXCLUDED_FINALLY})


class SeedResult(NamedTuple):
    seed_id: str
    note: str
    decision_a: str | None
    decision_b: str | None
    final: str | None
    status: str


def read_seeds(path: str) -> dict[str, str]:
    seeds = text_column_by_id(path, SEED_HEADERS, NOTE_COLUMN)
    if not seeds:
        raise ScreeningInputError(f"{path}: no seed ids below the header")
    return seeds


def seed_results(seeds: dict[str, str], decisions_a: dict[str, str], decisions_b: dict[str, str],
                 final: dict[str, str]) -> list[SeedResult]:
    results = []
    for seed_id, note in seeds.items():
        decisions = (decisions_a.get(seed_id), decisions_b.get(seed_id), final.get(seed_id))
        results.append(SeedResult(seed_id, note, *decisions, seed_status(*decisions)))
    return results


def seed_status(decision_a: str | None, decision_b: str | None, final: str | None) -> str:
    if decision_a is None and decision_b is None:
        return MISSING
    if final == "exclude":
        return EXCLUDED_FINALLY
    if final is None:
        return UNRESOLVED
    return EXCLUDED_BY_ONE if "exclude" in (decision_a, decision_b) else INCLUDED


def blocking_seeds(results: list[SeedResult] | None) -> list[SeedResult]:
    return [result for result in results or [] if result.status in BLOCKING_STATUSES]
