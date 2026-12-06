"""Tests for manuscript-review/scripts/prepare_review.py: the statistics recheck is merged into
machine.json, and a failing checker becomes one light finding instead of stopping the workspace.
Standard library only.

    python -m unittest discover tests
"""

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REVIEW = os.path.join(ROOT, "plugins", "academic-writing", "skills", "manuscript-review", "scripts")
sys.path.insert(0, REVIEW)
import prepare_review  # noqa: E402
import recheck_statistics  # noqa: E402

MANUSCRIPT = ("# Results\n\nWe saw 33 of 48 (0.712) and t(28) = 2.10, p = .045.\n\n"
              "## References\n\nSmith, J. (2020). A title. J, 1(1), 1-2.\n")


def prepare(text: str) -> tuple[int, list[dict], str]:
    with tempfile.TemporaryDirectory() as folder:
        source, workspace = os.path.join(folder, "naskah.md"), os.path.join(folder, "ws")
        with open(source, "w", encoding="utf-8") as handle:
            handle.write(text)
        with redirect_stdout(io.StringIO()):
            code = prepare_review.main([source, "--out", workspace])
        with open(os.path.join(workspace, "machine.json"), encoding="utf-8") as handle:
            machine = json.load(handle)
        with open(os.path.join(workspace, "manuscript.md"), encoding="utf-8") as handle:
            return code, machine, handle.read()


class StatisticsInMachineJson(unittest.TestCase):
    def test_statistics_findings_are_prefixed_and_merged(self):
        code, machine, _ = prepare(MANUSCRIPT)
        self.assertEqual(code, 0)
        statistics = [finding for finding in machine
                      if finding["message"].startswith("statistics: ")]
        self.assertEqual([(finding["line"], finding["weight"]) for finding in statistics],
                         [(3, "heavy")])

    def test_failing_statistics_check_is_one_light_finding(self):
        with mock.patch.object(recheck_statistics, "find_issues",
                               side_effect=RuntimeError("parser broke")):
            code, machine, frozen = prepare(MANUSCRIPT)
        self.assertEqual(code, 0)
        self.assertEqual(frozen, MANUSCRIPT)
        self.assertIn({"line": 0, "weight": "light",
                       "message": "statistics: machine check not run: parser broke"}, machine)
        self.assertFalse(any(finding["message"].startswith("statistics: ") and
                             finding["weight"] == "heavy" for finding in machine))


if __name__ == "__main__":
    unittest.main()
