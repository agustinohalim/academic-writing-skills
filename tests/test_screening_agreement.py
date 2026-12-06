"""Tests for scientific-article-writing/scripts/screening_agreement.py. Standard library only.

    python -m unittest discover tests
"""

import csv
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "plugins", "academic-writing", "skills",
                                "scientific-article-writing", "scripts"))
import screening_agreement as sa  # noqa: E402

CELL_DECISIONS = (("include", "include"), ("include", "exclude"), ("exclude", "include"),
                  ("exclude", "exclude"))
KAPPA_EXAMPLE = (20, 5, 10, 15)
SMALL_TABLE = (2, 1, 1, 2)
FLOW_THAT_ADDS_UP = ("| Identified: Scopus | 5 |", "| Identified, total | 8 |",
                     "| Screened (title/abstract) | 6 |", "| Excluded at title/abstract | 3 |",
                     "| Sought for retrieval | 3 |", "| Assessed for eligibility | 2 |",
                     "| Excluded with reasons: wrong population | 1 |", "| Included | 1 |",
                     "Every step adds up.")


def screener_csvs(cells):
    pairs = [pair for pair, count in zip(CELL_DECISIONS, cells) for _ in range(count)]
    rows_a = [f"r{number},{decision_a}" for number, (decision_a, _) in enumerate(pairs, 1)]
    rows_b = [f"r{number},{decision_b}" for number, (_, decision_b) in enumerate(pairs, 1)]
    return "id,decision\n" + "\n".join(rows_a) + "\n", "id,decision\n" + "\n".join(rows_b) + "\n"


class Base(unittest.TestCase):
    def setUp(self):
        self.workdir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.workdir.cleanup()

    def path(self, name):
        return os.path.join(self.workdir.name, name)

    def write(self, name, text):
        with open(self.path(name), "w", encoding="utf-8") as text_file:
            text_file.write(text)
        return self.path(name)

    def run_main(self, *args):
        stderr = io.StringIO()
        with redirect_stderr(stderr), redirect_stdout(io.StringIO()):
            code = sa.main([*args, "--out", self.path("report.md")])
        report = ""
        if os.path.exists(self.path("report.md")):
            with open(self.path("report.md"), encoding="utf-8") as report_file:
                report = report_file.read()
        return code, report, stderr.getvalue()

    def run_cells(self, cells, *options):
        text_a, text_b = screener_csvs(cells)
        return self.run_main(self.write("a.csv", text_a), self.write("b.csv", text_b), *options)


class Agreement(Base):
    def test_known_kappa_example(self):
        stats = sa.agreement_stats(KAPPA_EXAMPLE)
        expected = {"observed": 0.70, "kappa": 0.40, "pabak": 0.40, "prevalence_index": 0.10,
                    "bias_index": 0.10}
        for key, value in expected.items():
            self.assertAlmostEqual(stats[key], value, msg=key)
        code, report, _ = self.run_cells(KAPPA_EXAMPLE)
        self.assertEqual(code, 0)
        self.assertIn("| Cohen's kappa | 0.40 |", report)
        self.assertIn("| PABAK = 2·Po − 1 | 0.40 |", report)
        self.assertIn("kappa drops when inclusions are rare", report)

    def test_maybe_counts_as_include(self):
        screener_a = self.write("a.csv", "id,decision,reason\nr1,maybe,unclear\nr2,Maybe,\nr3,exclude,\n")
        screener_b = self.write("b.csv", "id,decision\nr1,include\nr2,exclude\nr3,exclude\n")
        code, report, _ = self.run_main(screener_a, screener_b)
        self.assertEqual(code, 0)
        self.assertIn("| A include | a = 1 | b = 1 |", report)
        self.assertIn("| A exclude | c = 0 | d = 1 |", report)
        self.assertIn("`maybe` counts as include", report)

    def test_yes_no_accepted(self):
        screener_a = self.write("a.csv", "id,decision\nr1,YES\nr2,No\n")
        screener_b = self.write("b.csv", "id,decision\nr1,include\nr2,exclude\n")
        code, report, _ = self.run_main(screener_a, screener_b)
        self.assertEqual(code, 0)
        self.assertIn("| Observed agreement Po | 1.00 |", report)


class Conflicts(Base):
    def test_conflicts_csv_lists_every_disagreement(self):
        self.run_cells(KAPPA_EXAMPLE, "--conflicts", self.path("conflicts.csv"))
        with open(self.path("conflicts.csv"), encoding="utf-8", newline="") as conflicts_file:
            rows = list(csv.reader(conflicts_file))
        self.assertEqual(rows[0], ["id", "screener_a", "screener_b", "adjudicated"])
        self.assertEqual(len(rows) - 1, 5 + 10)
        self.assertEqual(rows[1], ["r21", "include", "exclude", ""])
        self.assertTrue(all(row[3] == "" for row in rows[1:]))

    def test_adjudication_resolves_conflicts(self):
        adjudicated = self.write("adj.csv", "id,decision\nr3,include\nr4,exclude\n")
        code, report, _ = self.run_cells(SMALL_TABLE, "--adjudicated", adjudicated)
        self.assertEqual(code, 0)
        self.assertIn("Still unresolved after adjudication: none.", report)

    def test_unresolved_conflicts_exit_1(self):
        adjudicated = self.write("adj.csv", "id,decision\nr3,include\n")
        code, report, _ = self.run_cells(SMALL_TABLE, "--adjudicated", adjudicated)
        self.assertEqual(code, 1)
        self.assertIn("Still unresolved after adjudication: r4.", report)


class Prisma(Base):
    def run_flow(self, counts):
        adjudicated = self.write("adj.csv", "id,decision\nr3,include\nr4,exclude\n")
        prisma = self.write("counts.json", json.dumps(counts))
        return self.run_cells(SMALL_TABLE, "--adjudicated", adjudicated, "--prisma", prisma)

    def test_flow_adds_up(self):
        code, report, _ = self.run_flow({"records_identified": {"Scopus": 5, "PubMed": 3},
                                         "duplicates_removed": 2, "reports_not_retrieved": 1,
                                         "fulltext_excluded": {"wrong population": 1}})
        self.assertEqual(code, 0)
        for line in FLOW_THAT_ADDS_UP:
            self.assertIn(line, report)

    def test_mismatch_listed_and_exit_1(self):
        code, report, _ = self.run_flow({"records_identified": {"Scopus": 8}, "duplicates_removed": 1,
                                         "reports_not_retrieved": 0, "fulltext_excluded": {"design": 9}})
        self.assertEqual(code, 1)
        self.assertIn("screened = identified - duplicates = 7, but the screening files hold 6 records",
                      report)
        self.assertIn("included is negative (-5)", report)

    def test_malformed_counts_exit_2_naming_the_key(self):
        complete = {"records_identified": {"Scopus": 8}, "duplicates_removed": 2,
                    "reports_not_retrieved": 0, "fulltext_excluded": {}}
        broken = {"duplicates_removed": {name: count for name, count in complete.items()
                                         if name != "duplicates_removed"},
                  "reports_not_retrieved": dict(complete, reports_not_retrieved="1"),
                  "records_identified": dict(complete, records_identified={"Scopus": -1})}
        for key, counts in broken.items():
            code, _, stderr = self.run_flow(counts)
            self.assertEqual(code, 2, key)
            self.assertIn(key, stderr)


class Inputs(Base):
    def test_ids_missing_from_one_file_exit_1(self):
        screener_a = self.write("a.csv", "id,decision\nr1,include\nr2,exclude\nr3,exclude\n")
        screener_b = self.write("b.csv", "id,decision\nr1,include\nr2,exclude\n")
        code, report, _ = self.run_main(screener_a, screener_b)
        self.assertEqual(code, 1)
        self.assertIn("ids only in screener A's file (1): r3", report)

    def test_unknown_decision_exit_2_names_row(self):
        screener_a = self.write("a.csv", "id,decision\nr1,include\nr2,perhaps\n")
        screener_b = self.write("b.csv", "id,decision\nr1,include\nr2,exclude\n")
        code, _, stderr = self.run_main(screener_a, screener_b)
        self.assertEqual(code, 2)
        self.assertIn("perhaps", stderr)
        self.assertIn("line 3", stderr)

    def test_bad_header_exit_2(self):
        screener_a = self.write("a.csv", "record,verdict\nr1,include\n")
        screener_b = self.write("b.csv", "id,decision\nr1,include\n")
        code, _, stderr = self.run_main(screener_a, screener_b)
        self.assertEqual(code, 2)
        self.assertIn("record,verdict", stderr)

    def test_duplicate_id_within_one_file_exit_2(self):
        screener_a = self.write("a.csv", "id,decision\nr1,include\nr1,exclude\n")
        screener_b = self.write("b.csv", "id,decision\nr1,include\n")
        code, _, stderr = self.run_main(screener_a, screener_b)
        self.assertEqual(code, 2)
        self.assertIn("line 3", stderr)

    def test_unreadable_file_exit_2(self):
        screener_b = self.write("b.csv", "id,decision\nr1,include\n")
        code, report, stderr = self.run_main(self.path("absent.csv"), screener_b)
        self.assertEqual((code, report), (2, ""))
        self.assertIn("absent.csv", stderr)


if __name__ == "__main__":
    unittest.main()
