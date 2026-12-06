"""Agreement between two screeners on the ids both screened: the 2x2 include/exclude table (maybe
counts as include), observed agreement Po, Cohen's kappa, PABAK, and the prevalence and bias
indices. The table is (a, b, c, d): both include, only A includes, only B includes, both exclude."""

from .decision_files import binary_decision

CELL_ORDER = (("include", "include"), ("include", "exclude"), ("exclude", "include"),
              ("exclude", "exclude"))


def match_screeners(decisions_a, decisions_b):
    common = decisions_a.keys() & decisions_b.keys()
    paired = {record_id: (decisions_a[record_id], decisions_b[record_id]) for record_id in sorted(common)}
    return paired, sorted(decisions_a.keys() - common), sorted(decisions_b.keys() - common)


def contingency(paired):
    binary_pairs = [(binary_decision(decision_a), binary_decision(decision_b))
                    for decision_a, decision_b in paired.values()]
    return tuple(binary_pairs.count(cell) for cell in CELL_ORDER)


def agreement_stats(table):
    both_include, only_a_includes, only_b_includes, both_exclude = table
    total = sum(table)
    if total == 0:
        return {"n": 0}
    observed = (both_include + both_exclude) / total
    expected = expected_agreement(table)
    return {"n": total, "observed": observed, "expected": expected,
            "kappa": cohen_kappa(observed, expected), "pabak": 2 * observed - 1,
            "prevalence_index": abs(both_include - both_exclude) / total,
            "bias_index": abs(only_a_includes - only_b_includes) / total}


def expected_agreement(table):
    both_include, only_a_includes, only_b_includes, _ = table
    total = sum(table)
    a_include_share = (both_include + only_a_includes) / total
    b_include_share = (both_include + only_b_includes) / total
    return a_include_share * b_include_share + (1 - a_include_share) * (1 - b_include_share)


def cohen_kappa(observed, expected):
    return None if expected == 1 else (observed - expected) / (1 - expected)
