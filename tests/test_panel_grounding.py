"""Tests for manuscript-review/scripts/grounding: absence claims checked against the frozen
manuscript (wired into consolidate_review.py and report.md) and suggested literature checked against
OpenAlex (check_literature_leads.py, with search_works mocked; never the network). Standard library
only.

    python -m unittest discover tests
"""

import datetime
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REVIEW = os.path.join(ROOT, "plugins", "academic-writing", "skills", "manuscript-review", "scripts")
sys.path.insert(0, REVIEW)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grounding  # noqa: E402
import review_schema  # noqa: E402
import test_manuscript_review as review_fixtures  # noqa: E402
import verify_references  # noqa: E402
from grounding import check_literature_leads  # noqa: E402
from literature_search import NetworkError  # noqa: E402

run, finding, role_file = review_fixtures.run, review_fixtures.finding, review_fixtures.role_file
MANUSCRIPT = review_fixtures.MANUSCRIPT
DISCUSSION = "A pooled target builds regional base rates into the label."
RESULTS = "Rankings agree in 81% of resamples under a per-unit target (Table 1)."
INTRO = "Whether rankings transfer is"
FOUND_QUERY = "spatial cross-validation crop yield"
EMPTY_QUERY = "label definition transfer across regions"
FOUND_WORK = {"title": "Spatial validation | of yield models", "year": 2021,
              "doi": "10.1000/yield", "cited_by": 7, "first_author": "Lee"}
SCORES = dict.fromkeys(review_schema.DIMENSIONS, 3)


class Workspace(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def prepare(self, name="r1", text=MANUSCRIPT):
        """A workspace prepared by prepare_review.py from text."""
        source = os.path.join(self.tmp, name + ".md")
        with open(source, "w", encoding="utf-8") as f:
            f.write(text)
        ws = os.path.join(self.tmp, name)
        completed = run(os.path.join(REVIEW, "prepare_review.py"), source, "--out", ws)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        return ws

    def consolidate(self, ws):
        """(completed process, findings_final.json, report.md text)."""
        completed = run(os.path.join(REVIEW, "consolidate_review.py"), ws)
        with open(os.path.join(ws, "findings_final.json"), encoding="utf-8") as f:
            final = json.load(f)
        with open(os.path.join(ws, "report.md"), encoding="utf-8") as f:
            return completed, final, f.read()


class AbsenceTerms(unittest.TestCase):
    def test_term_found_on_its_lines(self):
        lines = ["No interval here.", "The 95% CI was 0.7-0.9.", "", "A second 95% CI."]
        self.assertEqual(grounding.cari_istilah("95% CI", lines), [2, 4])

    def test_word_boundary_keeps_ci_out_of_specific(self):
        lines = ["A specific case.", "CIs were wide.", "(CI 0.7-0.9)"]
        self.assertEqual(grounding.cari_istilah("CI", lines), [3])

    def test_term_matched_on_normalised_lowercase_text(self):
        lines = ["**Confidence   interval** of the `AUC`", "confidence interval"]
        self.assertEqual(grounding.cari_istilah("Confidence Interval", lines), [1, 2])
        self.assertEqual(grounding.cari_istilah("of the AUC", lines), [1])

    def test_reference_list_lines_count(self):
        lines = MANUSCRIPT.splitlines()
        self.assertEqual(grounding.cari_istilah("A study of evaluation", lines), [25])

    def test_lines_capped_at_five(self):
        lines = ["external validation"] * 7
        found = grounding.cek_ketiadaan({"absent": ["external validation"]}, lines)
        self.assertEqual(found, [{"term": "external validation", "lines": [1, 2, 3, 4, 5]}])

    def test_only_terms_that_occur_are_reported(self):
        lines = MANUSCRIPT.splitlines()
        found = grounding.cek_ketiadaan({"absent": ["pooled target", "calibration curve"]}, lines)
        self.assertEqual(found, [{"term": "pooled target", "lines": [6, 21]}])

    def test_finding_without_absent_gives_empty_list(self):
        lines = MANUSCRIPT.splitlines()
        self.assertEqual(grounding.cek_ketiadaan(finding("Title", DISCUSSION), lines), [])
        self.assertEqual(grounding.cek_ketiadaan({"absent": "pooled target"}, lines), [])


class AbsenceHeuristic(unittest.TestCase):
    def test_each_absence_phrase_in_problem_or_title_is_flagged(self):
        for phrase in grounding.FRASA_KETIADAAN:
            with self.subTest(phrase=phrase):
                in_problem = {"title": "Uncertainty", "problem": f"The interval {phrase} here."}
                in_title = {"title": f"Interval {phrase.upper()}", "problem": "Matters."}
                self.assertTrue(grounding.klaim_tanpa_istilah(in_problem))
                self.assertTrue(grounding.klaim_tanpa_istilah(in_title))

    def test_finding_with_absent_terms_is_not_flagged(self):
        claim = {"title": "Interval not reported", "problem": "Matters.",
                 "absent": ["confidence interval"]}
        self.assertFalse(grounding.klaim_tanpa_istilah(claim))

    def test_finding_without_absence_phrase_is_not_flagged(self):
        self.assertFalse(grounding.klaim_tanpa_istilah(finding("Scope overstated", DISCUSSION)))


class GroundingSchema(unittest.TestCase):
    def errors(self, **fields):
        data = {"role": "domain", "scores": SCORES,
                "findings": [finding("Gap", DISCUSSION, **fields)]}
        return review_schema.validasi("domain", data)

    def test_valid_absent_and_query_give_no_error(self):
        self.assertEqual(self.errors(absent=["confidence interval", "95% CI"],
                                     literature_query=FOUND_QUERY), [])

    def test_absent_not_a_list_is_schema_error(self):
        self.assertEqual(self.errors(absent="confidence interval"),
                         ["domain finding 1: 'absent' must be a list of 1-5 search terms"])

    def test_absent_with_short_or_empty_term_is_schema_error(self):
        for absent in (["CI"], ["   "], [], ["confidence interval", 95]):
            with self.subTest(absent=absent):
                self.assertEqual(len(self.errors(absent=absent)), 1)

    def test_absent_with_more_than_five_terms_is_schema_error(self):
        self.assertEqual(len(self.errors(absent=[f"term {n}" for n in range(6)])), 1)

    def test_query_outside_two_to_fifteen_words_is_schema_error(self):
        for query in ("crop", " ".join(["word"] * 16)):
            with self.subTest(query=query):
                self.assertEqual(self.errors(literature_query=query),
                                 ["domain finding 1: 'literature_query' must be 2-15 words"])

    def test_query_not_a_string_is_schema_error(self):
        self.assertEqual(len(self.errors(literature_query=["crop", "yield"])), 1)


class AbsenceInConsolidation(Workspace):
    def test_found_term_gives_cluster_absence_found_with_lines(self):
        ws = self.prepare()
        role_file(ws, "methods", [finding("Base rates", DISCUSSION, absent=["pooled target"])])
        _, final, _ = self.consolidate(ws)
        self.assertEqual(final["clusters"][0]["absence_found"],
                         [{"term": "pooled target", "lines": [6, 21]}])

    def test_report_has_check_line_and_appendix(self):
        ws = self.prepare()
        role_file(ws, "methods", [
            finding("Base rates", DISCUSSION, absent=["pooled target", "regional base rates"]),
            finding("Invented", "this sentence is not in the manuscript anywhere")])
        _, _, report = self.consolidate(ws)
        self.assertIn("**Check.** The manuscript mentions pooled target at L6, L21, regional base "
                      "rates at L21; confirm the absence before acting.", report)
        self.assertIn("## Absence claims the manuscript may contradict (1)", report)
        self.assertIn("- (methods) Base rates — pooled target: L6, L21; regional base rates: L21",
                      report)
        self.assertLess(report.index("## Absence claims"), report.index("## Findings set aside"))

    def test_term_not_found_adds_no_line(self):
        ws = self.prepare()
        role_file(ws, "methods", [finding("Base rates", DISCUSSION, absent=["calibration curve"])])
        _, final, report = self.consolidate(ws)
        self.assertEqual(final["clusters"][0]["absence_found"], [])
        self.assertNotIn("**Check.**", report)
        self.assertNotIn("## Absence claims", report)

    def test_merged_cluster_unions_terms_and_lines(self):
        ws = self.prepare()
        role_file(ws, "methods", [finding("Base rates", DISCUSSION, absent=["pooled target"])])
        role_file(ws, "domain", [finding("Base rates in label", DISCUSSION,
                                         absent=["pooled target", "per-unit target"])])
        _, final, _ = self.consolidate(ws)
        cluster = final["clusters"][0]
        self.assertEqual(cluster["consensus"], 2)
        self.assertEqual({found["term"]: found["lines"] for found in cluster["absence_found"]},
                         {"pooled target": [6, 21], "per-unit target": [6, 15]})

    def test_invalid_absent_keeps_finding_and_reports_schema_error(self):
        ws = self.prepare()
        role_file(ws, "methods", [finding("Base rates", DISCUSSION, absent="pooled target")])
        completed, final, report = self.consolidate(ws)
        self.assertEqual(completed.returncode, 1)
        self.assertEqual([c["title"] for c in final["clusters"]], ["Base rates"])
        self.assertIn("methods finding 1: 'absent' must be a list of 1-5 search terms", report)

    def test_absence_claim_without_terms_listed_in_appendix(self):
        ws = self.prepare()
        role_file(ws, "methods", [finding("Confidence interval not reported", RESULTS)])
        _, _, report = self.consolidate(ws)
        self.assertIn("## Absence claimed without search terms (1)", report)
        self.assertIn(grounding.laporan_ketiadaan.PENGANTAR_TANPA_ISTILAH, report)
        self.assertIn("- (methods) Confidence interval not reported", report)

    def test_role_files_without_new_fields_give_empty_absence_found(self):
        ws = self.prepare()
        role_file(ws, "methods", [finding("Base rates", DISCUSSION), finding("Scope", RESULTS)])
        completed, final, report = self.consolidate(ws)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual([c["absence_found"] for c in final["clusters"]], [[], []])
        self.assertNotIn("## Absence", report)
        self.assertNotIn("**Suggested search.**", report)

    def test_cluster_with_query_gets_suggested_search_line(self):
        ws = self.prepare()
        role_file(ws, "domain", [finding("Related work", DISCUSSION, literature_query=FOUND_QUERY)])
        _, _, report = self.consolidate(ws)
        self.assertIn(f"**Suggested search.** {FOUND_QUERY} (verify with check_literature_leads.py "
                      "before citing anything)", report)


class LiteratureLeads(Workspace):
    def setUp(self):
        super().setUp()
        self.saved_settings = dict(verify_references.SETTINGS)
        self.answers = {FOUND_QUERY: (12, [FOUND_WORK]), EMPTY_QUERY: (0, [])}
        self.searches = []

    def tearDown(self):
        verify_references.SETTINGS.clear()
        verify_references.SETTINGS.update(self.saved_settings)
        super().tearDown()

    def fake_search(self, query, filters, limit, cache):
        self.searches.append((query, filters, limit))
        if query not in self.answers:
            raise NetworkError(f"OpenAlex unreachable for {query}")
        return self.answers[query]

    def leads(self, ws, *args):
        """(exit status, stdout, stderr) of check_literature_leads.main with search_works mocked."""
        stdout = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        stderr = io.StringIO()
        with mock.patch.object(check_literature_leads, "search_works", self.fake_search), \
                redirect_stdout(stdout), redirect_stderr(stderr):
            code = check_literature_leads.main([ws, *args])
        stdout.flush()
        return code, stdout.buffer.getvalue().decode("utf-8"), stderr.getvalue()

    def two_suggestions(self):
        ws = self.prepare()
        role_file(ws, "domain", [
            finding("Related work on validation", DISCUSSION, literature_query=FOUND_QUERY),
            finding("Prior label studies", INTRO, literature_query=EMPTY_QUERY)])
        self.consolidate(ws)
        return ws

    def read(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def test_hits_and_zero_hits_listed_with_exit_zero(self):
        ws = self.two_suggestions()
        code, stdout, _ = self.leads(ws)
        report_path = os.path.join(ws, "literature_leads.md")
        report = self.read(report_path)
        self.assertEqual(code, 0)
        self.assertEqual(stdout.strip(), "1/2 literature suggestions found published work; "
                                         f"report: {report_path}")
        self.assertTrue(report.startswith("# Literature leads: 1 of 2 suggestions found "
                                          "published work\n"))
        self.assertIn(f"OpenAlex, {datetime.date.today().isoformat()}", report)
        self.assertIn("## Related work on validation (domain, L21)", report)
        self.assertIn("| Spatial validation \\| of yield models | 2021 | 10.1000/yield | 7 |",
                      report)
        self.assertIn("## Prior label studies (domain, L10)", report)
        self.assertIn(grounding.laporan_pustaka.BARIS_NIHIL, report)

    def test_json_shape(self):
        ws = self.two_suggestions()
        json_path = os.path.join(self.tmp, "leads.json")
        self.leads(ws, "--json", json_path)
        payload = json.loads(self.read(json_path))
        self.assertEqual(set(payload), {"date", "database", "suggestions"})
        self.assertEqual(payload["database"], "OpenAlex")
        found = next(s for s in payload["suggestions"] if s["query"] == FOUND_QUERY)
        self.assertEqual(set(found), {"cluster", "title", "roles", "line", "query", "hits",
                                      "results"})
        self.assertEqual((found["title"], found["roles"], found["line"], found["hits"]),
                         ("Related work on validation", ["domain"], 21, 12))
        self.assertEqual(found["results"], [FOUND_WORK])

    def test_query_taken_from_member_of_merged_cluster(self):
        ws = self.prepare()
        role_file(ws, "editor", [finding("Base rates unexplained", DISCUSSION,
                                         severity="critical")])
        role_file(ws, "domain", [finding("Base rates in label", DISCUSSION,
                                         literature_query=FOUND_QUERY)])
        self.consolidate(ws)
        code, _, _ = self.leads(ws)
        self.assertEqual(code, 0)
        self.assertEqual([query for query, _, _ in self.searches], [FOUND_QUERY])
        self.assertIn("## Base rates unexplained (domain, editor, L21)",
                      self.read(os.path.join(ws, "literature_leads.md")))

    def test_late_non_critical_cluster_not_searched(self):
        ws = self.prepare()
        role_file(ws, "domain", [
            finding("Late major", DISCUSSION, literature_query=EMPTY_QUERY),
            finding("Late critical", RESULTS, severity="critical", literature_query=FOUND_QUERY)])
        self.consolidate(ws)
        final_path = os.path.join(ws, "findings_final.json")
        final = json.loads(self.read(final_path))
        for cluster in final["clusters"]:
            cluster["late"] = True
        with open(final_path, "w", encoding="utf-8") as f:
            json.dump(final, f)
        self.leads(ws)
        self.assertEqual([query for query, _, _ in self.searches], [FOUND_QUERY])

    def test_no_query_gives_one_line_report(self):
        ws = self.prepare()
        role_file(ws, "domain", [finding("Scope overstated", DISCUSSION)])
        self.consolidate(ws)
        code, stdout, _ = self.leads(ws)
        report = self.read(os.path.join(ws, "literature_leads.md"))
        self.assertEqual(code, 0)
        self.assertEqual(self.searches, [])
        self.assertIn(grounding.laporan_pustaka.BARIS_TANPA_KUERI, report)
        self.assertNotIn("\n## ", report)
        self.assertTrue(stdout.startswith("0/0 literature suggestions"))

    def test_network_error_exit_one_and_nothing_written(self):
        ws = self.two_suggestions()
        del self.answers[EMPTY_QUERY]
        json_path = os.path.join(self.tmp, "leads.json")
        code, _, stderr = self.leads(ws, "--json", json_path)
        self.assertEqual(code, 1)
        self.assertEqual(len(stderr.strip().splitlines()), 1)
        self.assertFalse(os.path.exists(os.path.join(ws, "literature_leads.md")))
        self.assertFalse(os.path.exists(json_path))

    def test_workspace_without_findings_final_is_usage_error(self):
        ws = self.prepare()
        role_file(ws, "domain", [finding("Related", DISCUSSION, literature_query=FOUND_QUERY)])
        code, _, stderr = self.leads(ws)
        self.assertEqual(code, 2)
        self.assertEqual(len(stderr.strip().splitlines()), 1)
        self.assertEqual(self.searches, [])

    def test_unwritable_out_is_usage_error_one_line(self):
        ws = self.two_suggestions()
        code, _, stderr = self.leads(ws, "--out", os.path.join(self.tmp, "missing", "leads.md"))
        self.assertEqual(code, 2)
        self.assertEqual(len(stderr.strip().splitlines()), 1)

    def test_failed_json_write_removes_the_report(self):
        ws = self.two_suggestions()
        json_path = os.path.join(self.tmp, "missing", "leads.json")
        code, stdout, stderr = self.leads(ws, "--json", json_path)
        self.assertEqual(code, 2)
        self.assertEqual(len(stderr.strip().splitlines()), 1)
        self.assertIn("cannot write", stderr)
        self.assertEqual(stdout, "")
        self.assertFalse(os.path.exists(os.path.join(ws, "literature_leads.md")))

    def test_bad_option_is_usage_error_one_line(self):
        ws = self.two_suggestions()
        for args in (["--from-year", "soon"], ["--unknown"], ["--limit", "0"],
                     ["--limit", "-2"]):
            with self.subTest(args=args):
                code, _, stderr = self.leads(ws, *args)
                self.assertEqual(code, 2)
                self.assertEqual(len(stderr.strip().splitlines()), 1)
                self.assertIn("usage error", stderr)
        self.assertEqual(self.searches, [])

    def test_missing_workspace_argument_is_usage_error_one_line(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr), redirect_stdout(io.TextIOWrapper(io.BytesIO())):
            code = check_literature_leads.main([])
        self.assertEqual(code, 2)
        self.assertEqual(len(stderr.getvalue().strip().splitlines()), 1)

    def test_consolidated_workspace_without_findings_folder_is_usage_error(self):
        ws = self.two_suggestions()
        shutil.rmtree(os.path.join(ws, "findings"))
        code, _, stderr = self.leads(ws)
        self.assertEqual(code, 2)
        self.assertIn("not a workspace prepared by prepare_review.py", stderr)
        self.assertEqual(len(stderr.strip().splitlines()), 1)

    def test_unreadable_cache_is_usage_error_nothing_searched(self):
        ws = self.two_suggestions()
        cache_path = os.path.join(self.tmp, "cache.json")
        with open(cache_path, "w", encoding="utf-8") as f:
            f.write("not json")
        code, _, stderr = self.leads(ws, "--cache", cache_path)
        self.assertEqual(code, 2)
        self.assertEqual(len(stderr.strip().splitlines()), 1)
        self.assertEqual(self.searches, [])
        self.assertFalse(os.path.exists(os.path.join(ws, "literature_leads.md")))

    def test_from_year_and_limit_reach_the_search(self):
        ws = self.two_suggestions()
        self.leads(ws, "--from-year", "2015", "--limit", "3")
        self.assertEqual({(filters, limit) for _, filters, limit in self.searches},
                         {("from_publication_date:2015-01-01,type:article", 3)})


if __name__ == "__main__":
    unittest.main()
