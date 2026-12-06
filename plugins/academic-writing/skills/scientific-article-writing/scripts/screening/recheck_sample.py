"""The near-miss recheck sample: a deterministic random sample (random.Random(seed)) of the final
exclusions for a second reader to re-screen blind. Adjudicated exclusions are drawn first, then
exclusions where either screener said include or maybe, then the rest. Unresolved conflicts are not
exclusions and are never sampled."""

import csv
import random
from dataclasses import dataclass
from typing import NamedTuple

from .adjudication import find_conflicts

DEFAULT_RECHECK_SEED = 1
ADJUDICATED, NEAR_MISS, OTHER = "adjudicated exclusion", "near miss", "other exclusion"
STRATUM_ORDER = (ADJUDICATED, NEAR_MISS, OTHER)
NEAR_MISS_DECISIONS = frozenset({"include", "maybe"})
RECHECK_HEADER = ("id", "screener_a", "screener_b", "final", "reason_a", "reason_b",
                  "recheck_decision")


class RecheckRow(NamedTuple):
    record_id: str
    screener_a: str
    screener_b: str
    final: str
    stratum: str


@dataclass
class RecheckSample:
    rows: list[RecheckRow]
    requested: int
    available: int
    path: str | None = None


def draw_recheck_sample(paired: dict[str, tuple[str, str]], final: dict[str, str], size: int,
                        seed: int) -> RecheckSample:
    strata = exclusion_strata(paired, final)
    shuffler = random.Random(seed)
    ordered = []
    for stratum in STRATUM_ORDER:
        shuffler.shuffle(strata[stratum])
        ordered += strata[stratum]
    return RecheckSample(rows=ordered[:size], requested=size, available=len(ordered))


def exclusion_strata(paired: dict[str, tuple[str, str]],
                     final: dict[str, str]) -> dict[str, list[RecheckRow]]:
    conflict_ids = {conflict["id"] for conflict in find_conflicts(paired)}
    strata = {stratum: [] for stratum in STRATUM_ORDER}
    for record_id in sorted(record_id for record_id, decision in final.items()
                            if decision == "exclude"):
        decisions = paired[record_id]
        stratum = exclusion_stratum(record_id in conflict_ids, decisions)
        strata[stratum].append(RecheckRow(record_id, *decisions, "exclude", stratum))
    return strata


def exclusion_stratum(was_conflict: bool, decisions: tuple[str, str]) -> str:
    if was_conflict:
        return ADJUDICATED
    return NEAR_MISS if NEAR_MISS_DECISIONS & set(decisions) else OTHER


def write_recheck_csv(path: str, sample: RecheckSample, reasons_a: dict[str, str],
                      reasons_b: dict[str, str]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(RECHECK_HEADER)
        writer.writerows([row.record_id, row.screener_a, row.screener_b, row.final,
                          reasons_a.get(row.record_id, ""), reasons_b.get(row.record_id, ""), ""]
                         for row in sample.rows)
