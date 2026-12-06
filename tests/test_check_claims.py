"""Tests for research-integrity/scripts/check_claims.py and its claim_check package. Standard
library only; sources are .txt files, and the PDF tests replace pdftotext with a mock.

    python -m unittest discover tests
"""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "plugins", "academic-writing", "skills", "research-integrity", "scripts")
sys.path.insert(0, SCRIPTS)
import check_claims  # noqa: E402
import claim_check  # noqa: E402
from claim_check import sources  # noqa: E402

REFERENCES = """## References

Wibowo, A. (2020). Deep learning for crop yield prediction in smallholder farms. J. Tests, 12(3).

Lee, C. (2019). Soil moisture retrieval from radar backscatter. Remote Sens. Lett., 4(2), 5-9.
"""
WIBOWO_SOURCE = ("Introduction about agriculture in general and many other matters.\n\n"
                 "Convolutional networks predicted maize yield with lower error than regression."
                 "\fDiscussion of radar instruments and unrelated calibration details.")


def manuscript_with(body: str) -> str:
    return f"# Intro\n\n{body}\n\n{REFERENCES}"


def write_fixture(folder: str, manuscript: str, sources: dict[str, str]) -> str:
    sources_dir = os.path.join(folder, "sources")
    os.makedirs(sources_dir)
    for name, text in sources.items():
        with open(os.path.join(sources_dir, name), "w", encoding="utf-8") as handle:
            handle.write(text)
    path = os.path.join(folder, "naskah.md")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(manuscript)
    return path


def collect(manuscript: str, sources: dict[str, str]) -> list[dict]:
    with tempfile.TemporaryDirectory() as folder:
        path = write_fixture(folder, manuscript, sources)
        return claim_check.collect_claims(path, os.path.join(folder, "sources"), {},
                                          os.path.join(folder, "text"))


def make_claim(number: int, priority: str, verdict: str | None) -> dict:
    return {"id": f"C{number:03d}", "line": number, "sentence": f"Sentence {number}.",
            "citation": "(Wibowo, 2020)", "entry": "Wibowo, A. (2020). Title.", "source": None,
            "source_status": "found", "priority": priority, "passages": [], "verdict": verdict,
            "note": ""}


class Mapping(unittest.TestCase):
    def test_author_year_citation_maps_to_entry_and_file(self):
        claims = collect(manuscript_with("Maize yield was predicted by networks (Wibowo, 2020)."),
                         {"wibowo2020_crops.txt": WIBOWO_SOURCE, "lee2019.txt": "radar"})
        self.assertEqual(len(claims), 1)
        self.assertTrue(claims[0]["entry"].startswith("Wibowo"))
        self.assertTrue(claims[0]["source"].endswith("wibowo2020_crops.txt"))
        self.assertEqual(claims[0]["source_status"], "found")

    def test_numeric_citation_maps_to_nth_entry(self):
        claims = collect(manuscript_with("Radar can retrieve soil moisture [2]."),
                         {"Lee_2019.txt": "Radar backscatter retrieves soil moisture."})
        self.assertEqual(claims[0]["citation"], "[2]")
        self.assertTrue(claims[0]["entry"].startswith("Lee"))
        self.assertTrue(claims[0]["source"].endswith("Lee_2019.txt"))

    def test_map_file_wins_over_folder_search(self):
        with tempfile.TemporaryDirectory() as folder:
            body = manuscript_with("Networks predict yield (Wibowo, 2020).")
            manuscript = write_fixture(folder, body, {"wibowo2020.txt": WIBOWO_SOURCE})
            with open(os.path.join(folder, "chosen.txt"), "w", encoding="utf-8") as handle:
                handle.write("Networks predict yield.")
            map_path = os.path.join(folder, "sources.json")
            with open(map_path, "w", encoding="utf-8") as handle:
                json.dump({"Wibowo 2020": "chosen.txt"}, handle)
            out = os.path.join(folder, "out")
            with redirect_stderr(io.StringIO()):
                code = check_claims.main(["build", manuscript, "--sources",
                                          os.path.join(folder, "sources"), "--out", out,
                                          "--map", map_path])
            claims = claim_check.load_claims(out)
            self.assertTrue(os.path.isfile(os.path.join(out, "claims.md")))
        self.assertEqual(code, 0)
        self.assertTrue(claims[0]["source"].endswith("chosen.txt"))

    def test_missing_source_is_not_found(self):
        claims = collect(manuscript_with("Networks predict yield (Wibowo, 2020)."), {})
        self.assertEqual((claims[0]["source"], claims[0]["source_status"]), (None, "not_found"))


class Passages(unittest.TestCase):
    def test_passage_with_claim_words_ranks_first(self):
        claim = "Convolutional networks predicted maize yield (Wibowo, 2020)."
        claims = collect(manuscript_with(claim), {"wibowo2020.txt": WIBOWO_SOURCE})
        best = claims[0]["passages"][0]
        self.assertEqual(best["page"], 1)
        self.assertIn("Convolutional networks predicted maize yield", best["text"])
        self.assertNotIn("Introduction", best["text"])


class Priority(unittest.TestCase):
    def test_abstract_number_and_cue_are_high(self):
        manuscript = ("## Abstract\n\nYield models help farmers (Wibowo, 2020).\n\n"
                      "## Introduction\n\nError fell by 12 percent (Wibowo, 2020). Networks "
                      "outperformed regression (Wibowo, 2020). Radar sees soil (Lee, 2019).\n\n"
                      + REFERENCES)
        priorities = [claim["priority"] for claim in collect(manuscript, {})]
        self.assertEqual(priorities, ["high", "high", "high", "optional"])

    def test_every_tenth_remaining_sentence_is_sample(self):
        body = " ".join("Radar sees soil (Lee, 2019)." for _ in range(12))
        priorities = [claim["priority"] for claim in collect(manuscript_with(body), {})]
        self.assertEqual(priorities, ["optional"] * 9 + ["sample"] + ["optional"] * 2)


class Report(unittest.TestCase):
    def run_report(self, claims: list[dict]) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "claims.json"), "w", encoding="utf-8") as handle:
                json.dump(claims, handle)
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                code = check_claims.main(["report", folder])
            with open(os.path.join(folder, "claims_report.md"), encoding="utf-8") as handle:
                return code, handle.read()

    def test_unjudged_high_claim_blocks(self):
        code, report = self.run_report([make_claim(1, "high", None),
                                        make_claim(2, "optional", None)])
        self.assertEqual(code, 1)
        self.assertIn("not checked", report)
        self.assertIn("| unjudged | 1 | 0 | 1 |", report)

    def test_all_supported_passes(self):
        code, report = self.run_report([make_claim(1, "high", "supported"),
                                        make_claim(2, "sample", "supported")])
        self.assertEqual(code, 0)
        self.assertIn("| supported | 1 | 1 | 0 |", report)

    def test_invalid_verdict_blocks(self):
        code, report = self.run_report([make_claim(1, "high", "yes")])
        self.assertEqual(code, 1)
        self.assertIn("C001: verdict 'yes'", report)


class PdfSources(unittest.TestCase):
    def read(self, which: str | None, outcome: object, sibling: str | None = None):
        with tempfile.TemporaryDirectory() as folder:
            pdf = os.path.join(folder, "wibowo2020.pdf")
            with open(pdf, "wb") as handle:
                handle.write(b"%PDF-1.4")
            if sibling is not None:
                with open(os.path.join(folder, "wibowo2020.txt"), "w", encoding="utf-8") as handle:
                    handle.write(sibling)
            run = mock.Mock()
            if isinstance(outcome, BaseException):
                run.side_effect = outcome
            else:
                run.return_value = outcome
            with mock.patch.object(sources.shutil, "which", return_value=which), \
                    mock.patch.object(sources.subprocess, "run", run):
                return sources.read_source(pdf, os.path.join(folder, "text")), run

    def test_pdftotext_output_is_read_and_cached(self):
        done = subprocess.CompletedProcess([], 0, stdout=b"Page one\fPage two", stderr=b"")
        source, run = self.read("pdftotext", done)
        self.assertEqual((source.status, source.pages), ("found", ["Page one", "Page two"]))
        self.assertEqual(run.call_count, 1)

    def test_pdftotext_failures_mark_source_not_readable(self):
        failures = {
            "pdftotext failed (exit 1): Syntax Error: no trailer":
                subprocess.CalledProcessError(1, "pdftotext", stderr=b"Syntax Error:\nno trailer"),
            "pdftotext timed out after 120 s": subprocess.TimeoutExpired("pdftotext", 120),
            "pdftotext could not run": FileNotFoundError("pdftotext"),
        }
        for expected, failure in failures.items():
            with self.subTest(expected):
                source, _ = self.read("pdftotext", failure)
                self.assertEqual((source.status, source.pages), ("not_readable", []))
                self.assertIn(expected, source.message)

    def test_txt_extract_used_without_or_after_failing_pdftotext(self):
        missing, _ = self.read(None, AssertionError("pdftotext must not run"), sibling="Extract")
        self.assertEqual((missing.status, missing.pages), ("found", ["Extract"]))
        failed, _ = self.read("pdftotext", subprocess.TimeoutExpired("pdftotext", 120),
                              sibling="Extract")
        self.assertEqual((failed.status, failed.pages), ("found", ["Extract"]))

    def test_no_pdftotext_and_no_extract(self):
        source, run = self.read(None, AssertionError("pdftotext must not run"))
        self.assertEqual((source.status, source.message),
                         ("not_readable", sources.PDFTOTEXT_MISSING))
        run.assert_not_called()

    def test_failing_pdf_does_not_stop_build(self):
        with tempfile.TemporaryDirectory() as folder:
            manuscript = write_fixture(folder, manuscript_with("Networks predict yield "
                                                               "(Wibowo, 2020)."), {})
            with open(os.path.join(folder, "sources", "wibowo2020.pdf"), "wb") as handle:
                handle.write(b"%PDF-1.4")
            failure = subprocess.CalledProcessError(1, "pdftotext", stderr=b"I/O Error")
            out = os.path.join(folder, "out")
            with mock.patch.object(sources.shutil, "which", return_value="pdftotext"), \
                    mock.patch.object(sources.subprocess, "run", side_effect=failure), \
                    redirect_stderr(io.StringIO()):
                code = check_claims.main(["build", manuscript, "--sources",
                                          os.path.join(folder, "sources"), "--out", out])
            claims = claim_check.load_claims(out)
        self.assertEqual(code, 0)
        self.assertEqual(claims[0]["source_status"], "not_readable")
        self.assertIn("I/O Error", claims[0]["note"])


class UsageErrors(unittest.TestCase):
    def run_main(self, *args: str) -> tuple[int, str]:
        stderr = io.StringIO()
        with redirect_stderr(stderr), redirect_stdout(io.StringIO()):
            code = check_claims.main(list(args))
        return code, stderr.getvalue()

    def write(self, folder: str, name: str, text: str) -> str:
        path = os.path.join(folder, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def assert_usage_error(self, args: list[str], expected: str) -> None:
        code, stderr = self.run_main(*args)
        self.assertEqual(code, 2, stderr)
        self.assertIn(expected, stderr)
        self.assertEqual(len(stderr.strip().splitlines()), 1)

    def test_build_usage_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            manuscript = write_fixture(folder, manuscript_with("Yield (Wibowo, 2020)."), {})
            build = ["build", manuscript, "--sources", os.path.join(folder, "sources"),
                     "--out", os.path.join(folder, "out")]
            no_heading = self.write(folder, "intro.md", "# Intro\n\nYield (Wibowo, 2020).\n")
            cases = {
                "not found": ["build", os.path.join(folder, "missing.md")] + build[2:],
                "not a folder": build[:3] + [manuscript] + build[4:],
                "no reference-list heading": build[:1] + [no_heading] + build[2:],
                "--map: cannot read": build + ["--map", self.write(folder, "bad.json", "{oops")],
                "must be a JSON object": build + ["--map", self.write(folder, "list.json", "[]")],
                "no file for 'Wibowo 2020'": build + ["--map", self.write(
                    folder, "gone.json", json.dumps({"Wibowo 2020": "gone.pdf"}))],
                "cannot write the worksheet": build[:-1] + [manuscript],
            }
            for expected, args in cases.items():
                with self.subTest(expected):
                    self.assert_usage_error(args, expected)

    def test_report_usage_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assert_usage_error(["report", folder], "not found")
            self.write(folder, "claims.json", "{not json")
            self.assert_usage_error(["report", folder], "cannot read")
            self.write(folder, "claims.json", json.dumps({"id": "C001"}))
            self.assert_usage_error(["report", folder], "expected a JSON list")
            self.write(folder, "claims.json", json.dumps([{"id": "C001", "verdict": None}]))
            self.assert_usage_error(["report", folder], "claim 1 lacks citation")


if __name__ == "__main__":
    unittest.main()
