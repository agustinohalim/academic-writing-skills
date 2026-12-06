"""Tests for research-integrity/scripts/check_retractions.py. Standard library only, no network:
fetch_json is replaced with canned OpenAlex and Crossref payloads (FakeNet from
test_verify_references).

    python -m unittest discover tests
"""

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.parse
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "plugins", "academic-writing", "skills", "research-integrity", "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_retractions as cr  # noqa: E402
import verify_references as vr  # noqa: E402
from test_verify_references import FakeNet  # noqa: E402

DOI_A = "10.1234/jt.2020.001"
DOI_B = "10.1234/jt.2021.002"
ENTRY_A = f"Wibowo, A. (2020). Deep learning for crop yield. J. Tests, 1. https://doi.org/{DOI_A}"
ENTRY_B = f"Sari, D. (2021). Soil moisture maps from radar. J. Tests, 2. https://doi.org/{DOI_B}"
BOOK = "Sugiyono. (2019). Metode penelitian kuantitatif. Bandung: Alfabeta."


def openalex_flag(doi: str, retracted: bool) -> dict:
    return {"doi": f"https://doi.org/{doi}", "display_name": "A work", "is_retracted": retracted}


def crossref_updates(cited_doi: str, notices: list[tuple[str, str]]) -> dict:
    items = [{"DOI": notice_doi, "update-to": [
        {"DOI": cited_doi, "type": kind, "updated": {"date-parts": [[2022, 3, 7]]}}]}
        for kind, notice_doi in notices]
    return {"status": "ok", "message": {"items": items}}


def routes_for(doi: str, retracted: bool, notices: list[tuple[str, str]]) -> list[tuple[str, dict]]:
    crossref = f"{vr.CROSSREF}/works?" + urllib.parse.urlencode({"filter": f"updates:{doi}"})
    return [(f"{vr.OPENALEX}/works/doi:{doi}", openalex_flag(doi, retracted)),
            (crossref, crossref_updates(doi, notices))]


class Base(unittest.TestCase):
    def setUp(self):
        self._fetch = vr.fetch_json
        self._settings = dict(vr.SETTINGS)

    def tearDown(self):
        vr.fetch_json = self._fetch
        vr.SETTINGS.clear()
        vr.SETTINGS.update(self._settings)

    def net(self, routes):
        vr.fetch_json = FakeNet(routes)
        return vr.fetch_json

    def check(self, text):
        return cr.check_entry(vr.parse_entry(text), cache={})


class Statuses(Base):
    def test_openalex_retracted(self):
        self.net(routes_for(DOI_A, True, []))
        self.assertEqual(self.check(ENTRY_A)["status"], "retracted")

    def test_crossref_retraction_notice(self):
        self.net(routes_for(DOI_A, False, [("retraction", "10.1234/notice.1")]))
        result = self.check(ENTRY_A)
        self.assertEqual(result["status"], "retracted")
        self.assertEqual(result["notices"],
                         [{"kind": "retraction", "doi": "10.1234/notice.1", "date": "2022-03-07"}])

    def test_expression_of_concern(self):
        self.net(routes_for(DOI_A, False, [("expression_of_concern", "10.1234/eoc.1")]))
        self.assertEqual(self.check(ENTRY_A)["status"], "concern")

    def test_correction_only(self):
        self.net(routes_for(DOI_A, False, [("correction", "10.1234/corr.1")]))
        self.assertEqual(self.check(ENTRY_A)["status"], "corrected")

    def test_no_doi_makes_no_request(self):
        net = self.net([])
        self.assertEqual(self.check(BOOK)["status"], "no_doi")
        self.assertEqual(net.urls, [])

    def test_network_error(self):
        def unreachable(url):
            raise vr.NetworkError("offline")
        vr.fetch_json = unreachable
        self.assertEqual(self.check(ENTRY_A)["status"], "error")

    def test_network_error_note_names_the_failure(self):
        def unreachable(url):
            raise vr.NetworkError("HTTP 503 for the API")
        vr.fetch_json = unreachable
        self.assertEqual(self.check(ENTRY_A)["note"], "HTTP 503 for the API")

    def test_malformed_crossref_notice_is_error_not_crash(self):
        crossref = f"{vr.CROSSREF}/works?" + urllib.parse.urlencode({"filter": f"updates:{DOI_A}"})
        notice = {"DOI": "10.1234/notice.1", "update-to": [{"DOI": DOI_A, "type": "retraction"}]}
        self.net([(f"{vr.OPENALEX}/works/doi:{DOI_A}", openalex_flag(DOI_A, False)),
                  (crossref, {"status": "ok", "message": {"items": [notice]}})])
        result = self.check(ENTRY_A)
        self.assertEqual(result["status"], "error")
        self.assertIn("unreadable API response", result["note"])


class Main(Base):
    def run_main(self, text, *args):
        with tempfile.TemporaryDirectory() as folder:
            manuscript = os.path.join(folder, "naskah.md")
            with open(manuscript, "w", encoding="utf-8") as handle:
                handle.write(text)
            report_path, json_path = os.path.join(folder, "r.md"), os.path.join(folder, "r.json")
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                code = cr.main([manuscript, "--out", report_path, "--json", json_path,
                                "--delay", "0", *args])
            report, results = "", []
            if os.path.exists(report_path):
                with open(report_path, encoding="utf-8") as handle:
                    report = handle.read()
            if os.path.exists(json_path):
                with open(json_path, encoding="utf-8") as handle:
                    results = json.load(handle)
        return code, report, results

    def test_exit_1_only_with_retracted_entry(self):
        self.net(routes_for(DOI_A, True, []) + routes_for(DOI_B, False, []))
        code, report, results = self.run_main(
            f"# Intro\n\nText.\n\n# References\n\n{ENTRY_A}\n\n{ENTRY_B}\n")
        self.assertEqual(code, 1)
        self.assertEqual([result["status"] for result in results], ["retracted", "clear"])
        self.assertIn("| retracted (heavy) | 1 |", report)

    def test_exit_0_with_concern_and_correction(self):
        self.net(routes_for(DOI_A, False, [("expression_of_concern", "10.1234/eoc.1")])
                 + routes_for(DOI_B, False, [("erratum", "10.1234/err.1")]))
        code, report, results = self.run_main(
            f"# References\n\n{ENTRY_A}\n\n{ENTRY_B}\n\n{BOOK}\n")
        self.assertEqual(code, 0)
        self.assertEqual([result["status"] for result in results],
                         ["concern", "corrected", "no_doi"])
        self.assertIn("expression_of_concern 10.1234/eoc.1 (2022-03-07)", report)

    def test_exit_2_without_heading(self):
        code, _, _ = self.run_main("# Intro\n\nNo references.\n")
        self.assertEqual(code, 2)


class UsageErrors(Base):
    def run_main(self, *args):
        stderr = io.StringIO()
        with redirect_stderr(stderr), redirect_stdout(io.StringIO()):
            code = cr.main([*args, "--delay", "0"])
        return code, stderr.getvalue()

    def write(self, folder, name, text):
        path = os.path.join(folder, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def test_network_failure_marks_entry_and_run_goes_on(self):
        def unreachable(url):
            raise vr.NetworkError("offline")
        vr.fetch_json = unreachable
        with tempfile.TemporaryDirectory() as folder:
            manuscript = self.write(folder, "naskah.md", f"# References\n\n{ENTRY_A}\n")
            report = os.path.join(folder, "r.md")
            code, _ = self.run_main(manuscript, "--out", report)
            with open(report, encoding="utf-8") as handle:
                row = handle.read().splitlines()[-1]
        self.assertTrue(row.startswith("| 1 | error |") and row.endswith("| offline |"), row)
        self.assertEqual(code, 0)

    def test_exit_2_messages(self):
        self.net(routes_for(DOI_A, False, []))
        with tempfile.TemporaryDirectory() as folder:
            missing = os.path.join(folder, "missing.md")
            listed = self.write(folder, "naskah.md", f"# References\n\n{ENTRY_A}\n")
            cases = {
                "not found": [missing],
                "No reference-list heading": [self.write(folder, "intro.md", "# Intro\n\nText.\n")],
                "The reference list is empty.": [self.write(folder, "empty.md", "# References\n")],
                "cannot read cache": [listed, "--cache", self.write(folder, "c.json", "{oops")],
                "is not a JSON object": [listed, "--cache", self.write(folder, "l.json", "[]")],
                "cannot write output": [listed, "--out", folder],
            }
            for expected, args in cases.items():
                with self.subTest(expected):
                    code, stderr = self.run_main(*args)
                    self.assertEqual(code, 2)
                    self.assertIn(expected, stderr)
                    self.assertEqual(len(stderr.strip().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
