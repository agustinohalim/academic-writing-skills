"""Tests for research-integrity/scripts/changed_citations.py and its citation_recheck package.
Standard library only.

    python -m unittest discover tests
"""

import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "plugins", "academic-writing", "skills", "research-integrity", "scripts")
sys.path.insert(0, SCRIPTS)
import changed_citations  # noqa: E402
import citation_recheck  # noqa: E402
import claim_check  # noqa: E402
import verify_references as vr  # noqa: E402

WIBOWO = ("Wibowo, A. (2020). Deep learning for crop yield prediction in smallholder farms. "
          "J. Tests, 12(3). https://doi.org/10.1000/abc")
WIBOWO_EDITED = WIBOWO.replace("crop yield", "maize yield")
LEE = "Lee, C. (2019). Soil moisture retrieval from radar backscatter. Remote Sens. Lett., 4(2)."
PUTRA = "Putra, B. (2018). Rice paddies mapped from optical imagery. Agric. Syst., 7(1), 1-10."
HADI = "Hadi, E. (2021). Brand new satellite yield estimates for maize. J. New, 3, 4-5."
OLD_BODY = ("## Abstract\n\nRadar retrieves moisture (Lee, 2019).\n\n## Introduction\n\n"
            "Yields were predicted (Wibowo, 2020).\n\nPaddies were mapped (Putra, 2018).\n\n"
            "Plain paragraph without any citation.")


def manuscript(body: str, entries: list[str]) -> str:
    return f"# Paper\n\n{body}\n\n## References\n\n" + "\n\n".join(entries) + "\n"


def numbered(entries: list[tuple[int, str]]) -> list[str]:
    return [f"[{number}] {text}" for number, text in entries]


def write(folder: str, name: str, text: str) -> str:
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def write_bytes(folder: str, name: str, data: bytes) -> str:
    path = os.path.join(folder, name)
    with open(path, "wb") as handle:
        handle.write(data)
    return path


def write_zip_without_document(folder: str, name: str) -> str:
    path = os.path.join(folder, name)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("readme.txt", "not a Word file")
    return path


def run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = changed_citations.main(argv)
    return code, out.getvalue(), err.getvalue()


def recheck(old: str, new: str) -> tuple[str, dict]:
    with tempfile.TemporaryDirectory() as folder:
        out, json_path = os.path.join(folder, "recheck.md"), os.path.join(folder, "changed.json")
        code, _, _ = run([write(folder, "old.md", old), write(folder, "new.md", new),
                          "--out", out, "--json", json_path])
        with open(out, encoding="utf-8") as handle:
            text = handle.read()
        with open(json_path, encoding="utf-8") as handle:
            changes = json.load(handle)
    assert code == 0
    return text, changes


def parsed(entries: list[str]) -> list[dict]:
    return [vr.parse_entry(entry) for entry in entries]


def reference_entries(text: str) -> list[dict]:
    return parsed(vr.split_entries(vr.find_section(text)))


class ReferenceChanges(unittest.TestCase):
    def test_new_entry(self):
        changes = citation_recheck.compare_references(parsed([WIBOWO]), parsed([WIBOWO, HADI]))
        self.assertEqual((changes.new, changes.changed, changes.removed), ([1], [], []))

    def test_edited_entry_same_doi_changed_title(self):
        changes = citation_recheck.compare_references(parsed([WIBOWO, LEE]),
                                                      parsed([WIBOWO_EDITED, LEE]))
        self.assertEqual((changes.new, changes.changed), ([], [0]))

    def test_removed_entry_listed_only(self):
        text, changes = recheck(manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO]),
                                manuscript(OLD_BODY, [LEE, WIBOWO]))
        self.assertEqual([entry["author"] for entry in changes["removed"]], ["Putra"])
        self.assertEqual(changes["kept_lines"], [])
        self.assertNotIn("Putra", text)

    def test_blockquote_note_in_list_is_not_an_entry(self):
        note = "> Built 10 Nov 2026 from Crossref and OpenAlex metadata, not from memory."
        _, changes = recheck(manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO]),
                             manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO, note]))
        self.assertEqual((changes["new"], changes["changed"]), ([], []))


class KeptParagraphs(unittest.TestCase):
    def test_kept_when_citing_changed_entry(self):
        text, changes = recheck(manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO]),
                                manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO_EDITED]))
        self.assertEqual(changes["kept_lines"], [9])
        self.assertIn("<!-- new.md line 9 -->\nYields were predicted (Wibowo, 2020).", text)

    def test_kept_when_sentence_changed_with_unchanged_citation(self):
        new_body = OLD_BODY.replace("Paddies were mapped", "Paddies were mapped weekly")
        _, changes = recheck(manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO]),
                             manuscript(new_body, [LEE, PUTRA, WIBOWO]))
        self.assertEqual(changes["kept_lines"], [11])

    def test_unchanged_paragraph_dropped(self):
        new_body = OLD_BODY.replace("without any citation", "without a single citation")
        text, changes = recheck(manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO]),
                                manuscript(new_body, [LEE, PUTRA, WIBOWO]))
        self.assertEqual(changes["kept_lines"], [])
        self.assertNotIn("Radar retrieves", text)
        self.assertNotIn("Plain paragraph", text)


class RecheckFile(unittest.TestCase):
    def test_numbered_style_keeps_numbers(self):
        old = manuscript("## Introduction\n\nYields [1]. Radar [2].",
                         numbered([(1, WIBOWO), (2, LEE)]))
        new = manuscript("## Introduction\n\nYields [1]. Radar [2].\n\nMaize from space [12].",
                         numbered([(1, WIBOWO), (2, LEE), (12, HADI)]))
        text, _ = recheck(old, new)
        entries = reference_entries(text)
        cited = claim_check.find_citations("Maize from space [12].")[0]
        self.assertIn("- [12] Hadi", text)
        self.assertNotIn("Wibowo", text)
        self.assertEqual(entries[claim_check.match_entry(cited, entries)]["author"], "Hadi")

    def test_abstract_heading_only_when_kept(self):
        abstract_changed = OLD_BODY.replace("Radar retrieves", "Radar now retrieves")
        text, _ = recheck(manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO]),
                          manuscript(abstract_changed, [LEE, PUTRA, WIBOWO_EDITED]))
        self.assertIn("## Abstract\n\n<!-- new.md line 5 -->\nRadar now retrieves", text)
        self.assertIn("## Main text\n\n<!-- new.md line 9 -->", text)
        body_only, _ = recheck(manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO]),
                               manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO_EDITED]))
        self.assertNotIn("## Abstract", body_only)

    def test_recheck_parses_with_find_section(self):
        text, _ = recheck(manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO]),
                          manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO_EDITED]))
        entries = reference_entries(text)
        self.assertTrue(text.startswith("# Re-check after revision\n"))
        self.assertEqual([entry["author"] for entry in entries], ["Wibowo"])


class CommandLine(unittest.TestCase):
    def test_summary_and_json(self):
        with tempfile.TemporaryDirectory() as folder:
            old = write(folder, "old.md", manuscript(OLD_BODY, [LEE, PUTRA, WIBOWO]))
            new = write(folder, "new.md", manuscript(OLD_BODY + "\n\nMaize (Hadi, 2021).",
                                                     [LEE, WIBOWO_EDITED, HADI]))
            out, json_path = os.path.join(folder, "r.md"), os.path.join(folder, "c.json")
            code, summary, err = run([old, new, "--out", out, "--json", json_path])
            with open(json_path, encoding="utf-8") as handle:
                changes = json.load(handle)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("Reference entries: 1 new, 1 changed, 1 removed", summary)
        self.assertIn("new: Hadi 2021", summary)
        self.assertIn(f"python verify_references.py {out}", summary)
        self.assertEqual(sorted(changes), ["changed", "kept_lines", "new", "removed"])
        self.assertEqual(changes["changed"][0]["doi"], "10.1000/abc")

    def test_exit_2_file_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            new = write(folder, "new.md", manuscript(OLD_BODY, [LEE]))
            missing = os.path.join(folder, "old.md")
            code, _, err = run([missing, new, "--out", os.path.join(folder, "r.md")])
        self.assertEqual(code, 2)
        self.assertIn(f"not found: {missing}", err)

    def test_exit_2_no_reference_heading(self):
        with tempfile.TemporaryDirectory() as folder:
            old = write(folder, "old.md", manuscript(OLD_BODY, [LEE]))
            new = write(folder, "new.md", "# Paper\n\nNo list here (Lee, 2019).\n")
            code, _, err = run([old, new, "--out", os.path.join(folder, "r.md")])
        self.assertEqual(code, 2)
        self.assertIn(new, err)
        self.assertIn("no reference-list heading", err)

    def test_exit_2_unwritable_output(self):
        with tempfile.TemporaryDirectory() as folder:
            old = write(folder, "old.md", manuscript(OLD_BODY, [LEE]))
            new = write(folder, "new.md", manuscript(OLD_BODY, [LEE, HADI]))
            code, _, err = run([old, new, "--out", folder])
        self.assertEqual(code, 2)
        self.assertIn("cannot write", err)

    def test_exit_2_unreadable_reference_file(self):
        with tempfile.TemporaryDirectory() as folder:
            new = write(folder, "new.md", manuscript(OLD_BODY, [LEE]))
            olds = [write(folder, "not_zip.docx", "plain text, not a zip archive"),
                    write_zip_without_document(folder, "no_document.docx"),
                    write_bytes(folder, "latin1.bib", b"@article{k, title={Caf\xe9}}")]
            results = [(old, run([old, new, "--out", os.path.join(folder, "r.md")]))
                       for old in olds]
        for old, (code, _, err) in results:
            with self.subTest(old=old):
                self.assertEqual(code, 2)
                self.assertIn(f"cannot read {old}", err)
                self.assertEqual(len(err.strip().splitlines()), 1)

    def test_exit_2_unreadable_manuscript_text(self):
        with tempfile.TemporaryDirectory() as folder:
            old = write(folder, "old.md", manuscript(OLD_BODY, [LEE]))
            new = write(folder, "new.md", manuscript(OLD_BODY, [LEE, HADI]))
            denied = PermissionError(13, "Permission denied", new)
            with mock.patch.object(changed_citations, "open", side_effect=denied, create=True):
                code, _, err = run([old, new, "--out", os.path.join(folder, "r.md")])
        self.assertEqual(code, 2)
        self.assertIn(f"cannot read {new}", err)
        self.assertEqual(len(err.strip().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
