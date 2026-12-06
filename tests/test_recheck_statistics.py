"""Tests for research-integrity/scripts/recheck_statistics.py and its statistics_recheck package.
Standard library only.

    python -m unittest discover tests
"""

import io
import math
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "plugins", "academic-writing", "skills", "research-integrity", "scripts")
sys.path.insert(0, SCRIPTS)
import recheck_statistics as rs  # noqa: E402
import statistics_recheck as sr  # noqa: E402


class TailProbability(unittest.TestCase):
    def test_t_two_tailed_reference(self):
        self.assertAlmostEqual(sr.two_tailed_t(2.228, 10), 0.05, delta=1e-3)
        self.assertAlmostEqual(sr.two_tailed_t(2.0, 1), 1 - 2 / math.pi * math.atan(2.0), places=10)

    def test_chi2_upper_reference(self):
        self.assertAlmostEqual(sr.upper_chi2(5.991, 2), 0.05, delta=1e-3)
        self.assertAlmostEqual(sr.upper_chi2(5.991, 2), math.exp(-5.991 / 2), places=10)
        self.assertAlmostEqual(sr.upper_chi2(3.84, 1), sr.two_tailed_z(math.sqrt(3.84)), places=10)

    def test_z_two_tailed(self):
        self.assertAlmostEqual(sr.two_tailed_z(1.96), 0.0500, delta=1e-4)
        self.assertAlmostEqual(sr.upper_f(2.10 ** 2, 1, 28), sr.two_tailed_t(2.10, 28), places=10)

    def test_invalid_input_raises(self):
        for invalid in (lambda: sr.two_tailed_t(2.0, 0), lambda: sr.two_tailed_r(1.0, 10),
                        lambda: sr.upper_chi2(-1.0, 2), lambda: sr.upper_f(-1.0, 1, 1)):
            with self.assertRaises(ValueError):
                invalid()

    def test_invalid_input_messages(self):
        cases = {"degrees of freedom must be positive, got 1, 0": lambda: sr.upper_f(2.0, 1, 0),
                 "degrees of freedom must be positive, got -2": lambda: sr.upper_chi2(1.0, -2),
                 "r must lie strictly between -1 and 1, got -1": lambda: sr.two_tailed_r(-1.0, 5),
                 "chi-square must not be negative": lambda: sr.upper_chi2(-0.5, 1)}
        for expected, invalid in cases.items():
            with self.subTest(expected), self.assertRaisesRegex(ValueError, expected):
                invalid()


class TestStatistics(unittest.TestCase):
    def test_t_consistent_and_inconsistent(self):
        self.assertAlmostEqual(sr.two_tailed_t(2.10, 28), 0.0449, delta=1e-4)
        self.assertEqual(sr.check_p_values("t(28) = 2.10, p = .045"), [])
        self.assertEqual(sr.check_p_values("t(28) = 2.10, p < .05"), [])
        messages = sr.check_p_values("t(28) = 2.10, p = .030")
        self.assertEqual(len(messages), 1)
        self.assertIn("recomputed p = 0.0449", messages[0])
        self.assertNotIn("decision error", messages[0])

    def test_f_consistent(self):
        self.assertEqual(sr.check_p_values("F(2, 27) = 3.35, p = .050"), [])

    def test_chi2_consistent(self):
        self.assertEqual(sr.check_p_values("χ²(1) = 3.84, p = .05"), [])
        self.assertEqual(sr.check_p_values("chi2(1, N = 120) = 3.84, p = .05"), [])

    def test_r_consistent(self):
        self.assertEqual(sr.check_p_values("r(28) = .37, p = .044"), [])

    def test_decision_error_flagged(self):
        messages = sr.check_p_values("t(28) = 1.50, p = .03")
        self.assertEqual(len(messages), 1)
        self.assertIn("decision error", messages[0])

    def test_impossible_statistic_reported_not_raised(self):
        self.assertEqual(sr.check_p_values("t(0) = 2.10, p = .05"),
                         ["t(0) = 2.10: impossible as reported "
                          "(degrees of freedom must be positive, got 0)"])
        messages = sr.check_p_values("r(28) = 1.20, p = .01")
        self.assertEqual(len(messages), 1)
        self.assertIn("impossible as reported (r must lie strictly between -1 and 1", messages[0])

    def test_r_that_rounds_from_below_one_is_recomputed(self):
        self.assertEqual(sr.check_p_values("r(28) = .9995, p < .001"), [])
        self.assertEqual(sr.check_p_values("r(28) = 1.00, p < .001"), [])
        self.assertIn("recomputed p = 0.0000", sr.check_p_values("r(28) = 1.00, p = .50")[0])


class Proportions(unittest.TestCase):
    def test_consistent_fraction(self):
        self.assertEqual(sr.check_proportions("33 of 48 (0.688)"), [])

    def test_inconsistent_fraction_is_heavy(self):
        self.assertEqual(sr.check_proportions("33 of 48 (0.712)"),
                         ["33 of 48 = 0.6875, reported 0.712"])

    def test_consistent_percentage(self):
        self.assertEqual(sr.check_proportions("35 of 70 (50.0%)"), [])
        self.assertEqual(sr.check_proportions("35/70 (50.0%)"), [])


class Grim(unittest.TestCase):
    def test_consistent_mean(self):
        self.assertEqual(sr.grim_verdict("3.45", 20), "consistent")

    def test_inconsistent_mean(self):
        self.assertEqual(sr.grim_verdict("3.47", 20), "inconsistent")
        self.assertEqual(sr.grim_verdict("3.47", 200), "not testable")

    def test_invalid_input_raises(self):
        for invalid in (lambda: sr.grim_verdict("3.45", 0), lambda: sr.grim_verdict("3.45", 20, 0),
                        lambda: sr.grim_verdict("high", 20)):
            with self.assertRaises(ValueError):
                invalid()


class FindIssues(unittest.TestCase):
    def write(self, text: str) -> str:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "naskah.md")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def test_reference_list_and_quotes_skipped(self):
        path = self.write("# Results\n\n"
                          "> t(28) = 2.10, p = .030 in an editorial note\n"
                          "<!-- t(28) = 2.10,\np = .030 inside a comment -->\n"
                          "The effect held, t(28) = 2.10, p = .030.\n\n"
                          "## References\n\n"
                          "Smith, J. (2020). 33 of 48 (0.712) in a title. J, 1(1), 1-2.\n")
        heavy, light = rs.find_issues(path)
        self.assertEqual([line for line, _ in heavy], [6])
        self.assertEqual(light, [])

    def test_exit_1_on_heavy(self):
        heavy = self.write("# Results\n\nWe saw 33 of 48 (0.712).\n")
        clean = self.write("# Results\n\nWe saw 33 of 48 (0.688).\n")
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(rs.main([heavy]), 1)
            self.assertEqual(rs.main([clean, "--json"]), 0)
            self.assertEqual(rs.main(["--grim", "3.47", "20"]), 1)


class UsageErrors(unittest.TestCase):
    def test_argument_errors_exit_2(self):
        for argv in ([], ["--grim", "3.45"], ["--grim", "3.45", "20", "5", "6"],
                     ["--grim", "3.45", "twenty"], ["--grim", "3.45", "0"],
                     ["--grim", "high", "20"]):
            stderr = io.StringIO()
            with self.subTest(argv), redirect_stdout(io.StringIO()), redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as raised:
                    rs.main(argv)
                self.assertEqual(raised.exception.code, 2)
                self.assertIn("error:", stderr.getvalue())

    def test_manuscript_not_found_exit_2(self):
        stderr = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(stderr):
            code = rs.main([os.path.join(tempfile.gettempdir(), "no_such_naskah.md")])
        self.assertEqual(code, 2)
        self.assertIn("not found:", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
