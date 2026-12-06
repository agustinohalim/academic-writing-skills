"""Tests for research-integrity/scripts/check_numbers.py and its number_provenance package.
Standard library only.

    python -m unittest discover tests
"""

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import AbstractContextManager, redirect_stderr, redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "plugins", "academic-writing", "skills", "research-integrity", "scripts")
sys.path.insert(0, SCRIPTS)
import check_numbers  # noqa: E402
import number_provenance  # noqa: E402
from number_provenance import errors as provenance_errors  # noqa: E402

REFERENCES = "## References\n\nLee, C. (2019). Soil moisture retrieval. Remote Sens. Lett., 4.\n"


def manuscript_with(sections: str) -> str:
    return f"# A study\n\n{sections}\n\n{REFERENCES}"


def write(folder: str, name: str, text: str) -> str:
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def unsourced(sections: str, results: str) -> list[number_provenance.Finding]:
    with tempfile.TemporaryDirectory() as folder:
        manuscript = write(folder, "naskah.md", manuscript_with(sections))
        values = number_provenance.load_result_values([write(folder, "Hasil_1.md", results)])
        return number_provenance.find_unsourced(manuscript, values, 10).findings


def tokens(sections: str, results: str = "") -> list[str]:
    return [finding.token for finding in unsourced(sections, results)]


def run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = check_numbers.main(argv)
    return code, out.getvalue(), err.getvalue()


def refuse_open(refused: str) -> AbstractContextManager:
    def guarded_open(path, *args, **kwargs):
        if path == refused:
            raise PermissionError(13, "Permission denied", path)
        return open(path, *args, **kwargs)
    return mock.patch.object(provenance_errors, "open", side_effect=guarded_open, create=True)


class Sourced(unittest.TestCase):
    def test_exact_value_is_sourced(self):
        self.assertEqual(tokens("## Results\n\nAUC was 0.874 overall.", "auc 0.874"), [])

    def test_rounded_value_is_sourced(self):
        self.assertEqual(tokens("## Results\n\nAUC was 0.89.", "auc 0.8912"), [])
        self.assertEqual(tokens("## Results\n\nAUC was 0.88.", "auc 0.8912"), ["0.88"])

    def test_percent_matches_proportion(self):
        self.assertEqual(tokens("## Results\n\nRecall was 81% and 81.2 %.", "recall 0.8123"), [])
        self.assertEqual(tokens("## Results\n\nRecall was 81%.", "recall 81 (percent)"), [])

    def test_proportion_matches_percent(self):
        self.assertEqual(tokens("## Results\n\nA share of 0.81.", "share 81.2%"), [])
        self.assertEqual(tokens("## Results\n\nA share of 0.81.", "share 81.2"), ["0.81"])

    def test_decimal_comma_in_results(self):
        self.assertEqual(tokens("## Results\n\nBrier 0.89 and 1,234 visits.",
                                "brier 0,89; kunjungan 1.234"), [])

    def test_unicode_minus_matches_hyphen(self):
        self.assertEqual(tokens("## Results\n\nThe slope was −0.05.", "slope -0.05"), [])
        self.assertEqual(tokens("## Results\n\nThe slope was 0.05.", "slope −0.05"), ["0.05"])

    def test_folder_reads_result_suffixes_only(self):
        with tempfile.TemporaryDirectory() as folder:
            results = os.path.join(folder, "results")
            os.makedirs(results)
            write(results, "a.csv", "model,auc\nA,0.912\n")
            write(results, "b.json", '{"brier": 0.137}')
            write(results, "c.log", "0.555")
            values = number_provenance.load_result_values([results])
        self.assertEqual([os.path.basename(path) for path in values.files], ["a.csv", "b.json"])
        self.assertIn(0.912, values.values)
        self.assertNotIn(0.555, values.values)


class Skipped(unittest.TestCase):
    def test_year_skipped(self):
        self.assertEqual(tokens("## Results\n\nData from 2019 to 2024 were used."), [])

    def test_small_integer_skipped(self):
        self.assertEqual(tokens("## Results\n\nWe used 5 folds and 10 seeds, then 11 runs."),
                         ["11"])

    def test_cross_reference_skipped(self):
        text = ("## Results\n\nSee Table 2, Fig. 3, Figure 14, Section 4.1, §4.1, Eq. (2), S5 "
                "and Supplementary Table S13.")
        self.assertEqual(tokens(text), [])

    def test_citation_bracket_skipped(self):
        self.assertEqual(tokens("## Results\n\nAs shown before [3], [12–15], [21, 22]."), [])

    def test_version_doi_url_date_skipped(self):
        text = ("## Results\n\nCode v2.1 and v2.11.3 (doi:10.5281/zenodo.24097537, "
                "https://example.org/run/12.5) ran with Python 3.12 on 2026-12-06 and "
                "6 December 2026.")
        self.assertEqual(tokens(text), [])

    def test_backticks_and_identifiers_skipped(self):
        text = "## Results\n\nWith `lr = 0.003`, ResNet50 lowered CO2 and F1 rose for COVID-19."
        self.assertEqual(tokens(text), [])

    def test_bare_number_in_backticks_is_checked(self):
        text = "## Results\n\nRecall was `0.583` against `0.874`, `81%` and `qwen2.5`."
        self.assertEqual(tokens(text, "recall 0.874; share 0.81"), ["0.583"])

    def test_range_dash_is_not_a_minus(self):
        self.assertEqual(tokens("## Results\n\nRecall `80%–92%`.", "recall 0.80; 0.92"), [])

    def test_ignore_marker_skips_paragraph(self):
        text = ("## Results\n\n<!-- numbers: ignore -->\nOld numbers 0.333 and 0.444.\n\n"
                "Kept 0.555.\n\nInside <!-- numbers: ignore --> 0.666.")
        self.assertEqual(tokens(text), ["0.555"])


class Weight(unittest.TestCase):
    def test_abstract_is_heavy(self):
        findings = unsourced("## Abstract\n\nAccuracy was 0.91.", "")
        self.assertEqual([(finding.token, finding.weight) for finding in findings],
                         [("0.91", "heavy")])

    def test_table_is_heavy(self):
        findings = unsourced("## Methods\n\n| Model | AUC |\n|---|---|\n| A | 0.66 |", "")
        self.assertEqual([(finding.token, finding.weight) for finding in findings],
                         [("0.66", "heavy")])

    def test_results_section_is_heavy(self):
        findings = unsourced("## 3. Results\n\n### Accuracy\n\nThe model scored 0.77.", "")
        self.assertEqual(findings[0].weight, "heavy")
        self.assertEqual(findings[0].section, "Results / Accuracy")

    def test_introduction_is_light(self):
        findings = unsourced("## Introduction\n\nEarlier work reported 0.95.", "")
        self.assertEqual([(finding.section, finding.weight) for finding in findings],
                         [("Introduction", "light")])


class CommandLine(unittest.TestCase):
    def fixture(self, folder: str, sections: str) -> list[str]:
        manuscript = write(folder, "naskah.md", manuscript_with(sections))
        return [manuscript, "--results", write(folder, "Hasil_1.md", "auc 0.874\n")]

    def test_exit_0_when_only_light(self):
        with tempfile.TemporaryDirectory() as folder:
            code, out, _ = run(self.fixture(folder, "## Introduction\n\nEarlier 0.95.\n\n"
                                                    "## Results\n\nAUC 0.874."))
        self.assertEqual(code, 0)
        self.assertIn("1 light", out)

    def test_exit_1_when_heavy(self):
        with tempfile.TemporaryDirectory() as folder:
            code, out, _ = run(self.fixture(folder, "## Results\n\nAUC 0.875."))
        self.assertEqual(code, 1)
        self.assertIn("| HEAVY |", out)

    def test_report_table_and_json(self):
        with tempfile.TemporaryDirectory() as folder:
            report, json_path = os.path.join(folder, "r.md"), os.path.join(folder, "r.json")
            argv = self.fixture(folder, "## Results\n\nAUC 0.874 and 0.875 | x.")
            code, out, _ = run(argv + ["--out", report, "--json", json_path])
            with open(report, encoding="utf-8") as handle:
                text = handle.read()
            with open(json_path, encoding="utf-8") as handle:
                data = json.load(handle)
        self.assertEqual((code, out), (1, ""))
        self.assertIn("| Line | Section | Number | Context | Weight |", text)
        self.assertIn("0.875 \\| x.", text)
        self.assertEqual(data["summary"], {"checked": 2, "sourced": 1, "unsourced_heavy": 1,
                                           "unsourced_light": 0})
        self.assertEqual(data["findings"][0]["token"], "0.875")

    def test_exit_2_manuscript_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            results = write(folder, "Hasil_1.md", "0.5")
            code, _, err = run([os.path.join(folder, "missing.md"), "--results", results])
        self.assertEqual(code, 2)
        self.assertIn("not found", err)

    def test_exit_2_no_results_file(self):
        with tempfile.TemporaryDirectory() as folder:
            manuscript = write(folder, "naskah.md", manuscript_with("Text."))
            empty = os.path.join(folder, "empty")
            os.makedirs(empty)
            code, _, err = run([manuscript, "--results", empty])
            missing_code, _, missing_err = run([manuscript, "--results", "nope.md"])
        self.assertEqual((code, missing_code), (2, 2))
        self.assertIn("no results file found", err)
        self.assertIn("not found: nope.md", missing_err)

    def test_exit_2_unwritable_output(self):
        with tempfile.TemporaryDirectory() as folder:
            argv = self.fixture(folder, "## Results\n\nAUC 0.874.")
            code, _, err = run(argv + ["--out", folder])
        self.assertEqual(code, 2)
        self.assertIn("cannot write", err)
        self.assertEqual(len(err.strip().splitlines()), 1)

    def test_exit_2_unreadable_results_file(self):
        with tempfile.TemporaryDirectory() as folder:
            argv = self.fixture(folder, "## Results\n\nAUC 0.874.")
            with refuse_open(argv[2]):
                code, _, err = run(argv)
        self.assertEqual(code, 2)
        self.assertIn(f"cannot read {argv[2]}", err)
        self.assertEqual(len(err.strip().splitlines()), 1)

    def test_exit_2_unreadable_manuscript(self):
        with tempfile.TemporaryDirectory() as folder:
            argv = self.fixture(folder, "## Results\n\nAUC 0.874.")
            with refuse_open(argv[0]):
                code, _, err = run(argv)
        self.assertEqual(code, 2)
        self.assertIn(f"cannot read {argv[0]}", err)
        self.assertEqual(len(err.strip().splitlines()), 1)

    def test_exit_2_unlistable_results_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            manuscript = write(folder, "naskah.md", manuscript_with("Text."))
            denied = PermissionError(13, "Permission denied")
            with mock.patch.object(os, "listdir", side_effect=denied):
                code, _, err = run([manuscript, "--results", folder])
        self.assertEqual(code, 2)
        self.assertIn(f"--results: cannot list {folder}", err)
        self.assertEqual(len(err.strip().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
