"""Tests for scientific-article-writing/scripts/search_literature.py. Standard library only, no
network: verify_references.fetch_json is replaced with canned OpenAlex payloads.

    python -m unittest discover tests
"""

import datetime
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.parse
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, "plugins", "academic-writing", "skills")
sys.path.insert(0, os.path.join(SKILLS, "research-integrity", "scripts"))
sys.path.insert(0, os.path.join(SKILLS, "scientific-article-writing", "scripts"))
import verify_references as vr  # noqa: E402
import search_literature as sl  # noqa: E402


def openalex_work(work_id, title, doi=None):
    return {"id": f"https://openalex.org/{work_id}", "doi": f"https://doi.org/{doi}" if doi else None,
            "display_name": title, "publication_year": 2020,
            "authorships": [{"author": {"display_name": "Ann Lee"}}],
            "primary_location": {"source": {"display_name": "Journal of Tests"}},
            "cited_by_count": 3, "is_retracted": False, "type": "article"}


def search_page(works, count):
    return {"meta": {"count": count}, "results": works}


class FakeOpenAlex:
    def __init__(self, routes):
        self.routes, self.urls = routes, []

    def __call__(self, url):
        readable_url = urllib.parse.unquote_plus(url)
        self.urls.append(readable_url)
        return next((payload for fragment, payload in self.routes if fragment in readable_url), None)


class Base(unittest.TestCase):
    def setUp(self):
        self.saved_fetch = vr.fetch_json
        self.saved_settings = dict(vr.SETTINGS)
        self.saved_key = os.environ.pop("OPENALEX_API_KEY", None)
        self.workdir = tempfile.TemporaryDirectory()

    def tearDown(self):
        vr.fetch_json = self.saved_fetch
        vr.SETTINGS.clear()
        vr.SETTINGS.update(self.saved_settings)
        if self.saved_key is not None:
            os.environ["OPENALEX_API_KEY"] = self.saved_key
        self.workdir.cleanup()

    def path(self, name):
        return os.path.join(self.workdir.name, name)

    def read(self, name):
        with open(self.path(name), encoding="utf-8") as text_file:
            return text_file.read()

    def write(self, name, text):
        with open(self.path(name), "w", encoding="utf-8") as text_file:
            text_file.write(text)
        return self.path(name)

    def net(self, routes):
        vr.fetch_json = FakeOpenAlex(routes)
        return vr.fetch_json

    def run_main(self, *args):
        stderr = io.StringIO()
        with redirect_stderr(stderr), redirect_stdout(io.StringIO()):
            code = sl.main([*args, "--out", self.path("results.md")])
        return code, stderr.getvalue()


class Search(Base):
    def test_filter_built_from_years_and_type(self):
        net = self.net([("/works?", search_page([openalex_work("W1", "Deep learning for QT intervals")], 1))])
        code, _ = self.run_main("search", "deep learning ECG", "--from-year", "2018", "--to-year", "2020",
                                "--type", "article")
        self.assertEqual(code, 0)
        self.assertIn("filter=from_publication_date:2018-01-01,to_publication_date:2020-12-31,"
                      "type:article", net.urls[0])
        self.assertIn("search=deep learning ECG", net.urls[0])
        self.assertIn("| 1 | 2020 | Lee | Deep learning for QT intervals | Journal of Tests | 3 |",
                      self.read("results.md"))

    def test_pages_until_limit(self):
        works = [openalex_work(f"W{number}", f"Work {number}") for number in range(400)]
        net = self.net([("page=1&per_page", search_page(works[:200], 1000)),
                        ("page=2&per_page", search_page(works[200:], 1000))])
        code, _ = self.run_main("search", "ecg", "--limit", "250", "--json", self.path("results.json"))
        results = json.loads(self.read("results.json"))
        self.assertEqual(code, 0)
        self.assertEqual(len(net.urls), 2)
        self.assertTrue(all("per_page=200" in url and "filter=" not in url for url in net.urls))
        self.assertEqual((results["hits"], len(results["results"])), (1000, 250))


class Citations(Base):
    def test_cites_resolves_doi_to_work_id_first(self):
        net = self.net([("/works/doi:10.1000/example", openalex_work("W77", "Cited work", "10.1000/example")),
                        ("filter=cites:W77", search_page([openalex_work("W1", "Citing work")], 1))])
        code, _ = self.run_main("cites", "https://doi.org/10.1000/example")
        self.assertEqual(code, 0)
        self.assertIn("/works/doi:10.1000/example", net.urls[0])
        self.assertIn("filter=cites:W77", net.urls[1])
        self.assertIn("Citing work", self.read("results.md"))

    def test_refs_fetched_in_batches_of_50(self):
        reference_urls = [f"https://openalex.org/W{1000 + number}" for number in range(120)]
        net = self.net([("/works/W5", {"id": "https://openalex.org/W5", "referenced_works": reference_urls}),
                        ("filter=openalex:", search_page([openalex_work("W1000", "Referenced work")], 1))])
        code, _ = self.run_main("refs", "W5", "--limit", "120", "--json", self.path("results.json"))
        batch_urls = [url for url in net.urls if "filter=openalex:" in url]
        batch_sizes = [len(url.split("filter=openalex:")[1].split("&")[0].split("|")) for url in batch_urls]
        self.assertEqual(code, 0)
        self.assertEqual(batch_sizes, [50, 50, 20])
        self.assertIn("per_page=50", batch_urls[0])
        self.assertEqual(json.loads(self.read("results.json"))["hits"], 120)

    def test_work_unknown_to_openalex_exit_2(self):
        self.net([])
        code, stderr = self.run_main("refs", "W404")
        self.assertEqual(code, 2)
        self.assertIn("W404", stderr)
        self.assertFalse(os.path.exists(self.path("results.md")))

    def test_identifier_neither_work_id_nor_doi_exit_2(self):
        net = self.net([])
        code, stderr = self.run_main("cites", "not-an-id")
        self.assertEqual(code, 2)
        self.assertIn("not-an-id", stderr)
        self.assertEqual(net.urls, [])


class Library(Base):
    def marks(self, library_name, library_text, works):
        self.net([("/works?", search_page(works, len(works)))])
        library = self.write(library_name, library_text)
        self.run_main("search", "ecg", "--library", library, "--json", self.path("results.json"))
        return [row["in_library"] for row in json.loads(self.read("results.json"))["results"]]

    def test_marked_by_doi_from_bib(self):
        bib = "@article{lee2020, title = {Another wording}, doi = {10.1234/QT.A}, year = 2020}\n"
        works = [openalex_work("W1", "Deep learning for QT intervals", "10.1234/qt.a"),
                 openalex_work("W2", "Another wording", "10.1234/other")]
        self.assertEqual(self.marks("refs.bib", bib, works), [True, False])

    def test_marked_by_title_from_ris(self):
        ris = ("TY  - JOUR\nTI  - Heart rate variability in sleep\nER  - \n"
               "TY  - JOUR\nT1  - Something else\nDO  - 10.9999/x\nER  - \n")
        works = [openalex_work("W1", "Heart Rate Variability in Sleep!"), openalex_work("W2", "Unrelated")]
        self.assertEqual(self.marks("refs.ris", ris, works), [True, False])

    def test_marked_by_doi_and_title_from_csl_json(self):
        csl = json.dumps([{"DOI": "10.1234/A", "title": "Other"}, {"title": "Cafe study of ECG"}])
        works = [openalex_work("W1", "First", "10.1234/a"), openalex_work("W2", "Café study of ECG"),
                 openalex_work("W3", "Unrelated")]
        self.assertEqual(self.marks("refs.json", csl, works), [True, True, False])

    def test_unusable_library_exit_2(self):
        self.net([("/works?", search_page([openalex_work("W1", "Work")], 1))])
        for name, text in (("refs.txt", "a title"), ("refs.json", "{not json"), ("refs.json", '{"DOI": "x"}'),
                           ("refs.json", '[{"DOI": 7}]')):
            code, stderr = self.run_main("search", "ecg", "--library", self.write(name, text))
            self.assertEqual(code, 2, text)
            self.assertIn(name, stderr)
        self.assertEqual(self.run_main("search", "ecg", "--library", self.path("absent.bib"))[0], 2)


class Cache(Base):
    def run_cached(self, *options):
        return self.run_main("search", "ecg", "--cache", self.path("cache.json"), *options)

    def age_cache(self, days):
        cache = json.loads(self.read("cache.json"))
        fetched = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
        aged = {key: dict(entry, fetched=fetched) for key, entry in cache.items()}
        self.write("cache.json", json.dumps(aged))

    def test_reused_within_90_days(self):
        net = self.net([("/works?", search_page([openalex_work("W1", "Work")], 1))])
        self.run_cached()
        self.age_cache(90)
        self.run_cached()
        self.assertEqual(len(net.urls), 1)

    def test_refetched_after_90_days(self):
        net = self.net([("/works?", search_page([openalex_work("W1", "Work")], 1))])
        self.run_cached()
        self.age_cache(91)
        self.run_cached()
        self.assertEqual(len(net.urls), 2)

    def test_api_key_never_in_cache_file(self):
        net = self.net([("/works?", search_page([openalex_work("W1", "Work")], 1))])
        self.run_cached("--openalex-key", "SECRET-KEY-123", "--mailto", "someone@example.org")
        self.assertIn("api_key=SECRET-KEY-123", net.urls[0])
        self.assertNotIn("SECRET-KEY-123", self.read("cache.json"))
        self.assertNotIn("someone@example.org", self.read("cache.json"))

    def test_malformed_cache_exit_2_before_any_request(self):
        net = self.net([("/works?", search_page([openalex_work("W1", "Work")], 1))])
        for text in ("{broken", '{"https://api.openalex.org/works": {"data": {}}}'):
            self.write("cache.json", text)
            code, stderr = self.run_cached()
            self.assertEqual(code, 2, text)
            self.assertIn("cache.json", stderr)
        self.assertEqual(net.urls, [])


class Log(Base):
    def test_row_appended_with_hits_from_meta_count(self):
        self.net([("/works?", search_page([openalex_work("W1", "One"), openalex_work("W2", "Two")], 1234))])
        self.run_main("search", "deep learning", "--from-year", "2018", "--log", self.path("log.md"))
        last_row = self.read("log.md").splitlines()[-1]
        today = datetime.date.today().isoformat()
        self.assertEqual(last_row, f'| {today} | OpenAlex | search "deep learning" | '
                                   f'from_publication_date:2018-01-01 | 1234 | 2 | — |')

    def test_header_written_only_when_file_is_new(self):
        self.net([("/works?", search_page([openalex_work("W1", "One")], 1))])
        self.run_main("search", "ecg", "--log", self.path("log.md"))
        self.run_main("cites", "W9", "--log", self.path("log.md"))
        lines = self.read("log.md").splitlines()
        self.assertEqual(sum(line.startswith("| Date |") for line in lines), 1)
        self.assertEqual(len(lines), 4)
        self.assertIn('| cites "W9" |', lines[3])


class Main(Base):
    def test_network_error_exits_1_and_writes_nothing(self):
        def offline(url):
            raise vr.NetworkError("offline")

        vr.fetch_json = offline
        code, stderr = self.run_main("search", "ecg", "--json", self.path("results.json"),
                                     "--log", self.path("log.md"), "--cache", self.path("cache.json"))
        self.assertEqual(code, 1)
        self.assertIn("offline", stderr)
        for name in ("results.md", "results.json", "log.md", "cache.json"):
            self.assertFalse(os.path.exists(self.path(name)), name)

    def test_unwritable_output_exit_2(self):
        self.net([("/works?", search_page([openalex_work("W1", "Work")], 1))])
        code, stderr = self.run_main("search", "ecg", "--log", self.path(os.path.join("missing", "log.md")))
        self.assertEqual(code, 2)
        self.assertIn("cannot write output", stderr)

    def test_mailto_sent_only_when_given(self):
        net = self.net([("/works?", search_page([openalex_work("W1", "Work")], 1))])
        self.run_main("search", "ecg")
        self.run_main("search", "ecg", "--mailto", "someone@example.org")
        self.assertNotIn("mailto", net.urls[0])
        self.assertIn("mailto=someone@example.org", net.urls[1])


if __name__ == "__main__":
    unittest.main()
