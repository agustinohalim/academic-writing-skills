"""Disagreements between the two screeners: the conflicts CSV for the adjudicator, and the final
decisions once the adjudicated file is given. Without one, every conflict stays unresolved and is
not counted as excluded at title/abstract."""

import csv

from .decision_files import binary_decision

CONFLICT_HEADER = ("id", "screener_a", "screener_b", "adjudicated")


def find_conflicts(paired):
    return [{"id": record_id, "screener_a": decision_a, "screener_b": decision_b}
            for record_id, (decision_a, decision_b) in paired.items()
            if binary_decision(decision_a) != binary_decision(decision_b)]


def write_conflicts(path, conflicts):
    with open(path, "w", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(CONFLICT_HEADER)
        writer.writerows([conflict["id"], conflict["screener_a"], conflict["screener_b"], ""]
                         for conflict in conflicts)


def final_decisions(paired, adjudicated):
    rulings = adjudicated or {}
    conflict_ids = {conflict["id"] for conflict in find_conflicts(paired)}
    agreed = {record_id: binary_decision(decision_a) for record_id, (decision_a, _) in paired.items()
              if record_id not in conflict_ids}
    ruled = {record_id: binary_decision(rulings[record_id]) for record_id in conflict_ids
             if record_id in rulings}
    return agreed | ruled, sorted(conflict_ids - ruled.keys())
