"""Tests for scientific-article-writing/scripts/check_response.py. Standard library only.

    python -m unittest discover tests
"""

import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "plugins", "academic-writing", "skills",
                                "scientific-article-writing", "scripts"))
import check_response as cr  # noqa: E402

ORIGINAL = ["# Title", "", "## 1. Introduction", "", "Intro sentence one.", "", "## 2. Methods", "",
            "We used method A on the data.", "", "## 3. Results", "",
            "Accuracy was 0.80 on the test set.", "", "## 4. Discussion", "",
            "The method works on this data set.", ""]
CHANGED_LINE = 9
REVISED = ORIGINAL[:CHANGED_LINE - 1] + ["We used method A on the data, with five-fold "
                                         "cross-validation."] + ORIGINAL[CHANGED_LINE:]
TABLE_HEADER = "| # | Comment | Response | Change |"


def response_letter(rows, header=TABLE_HEADER, heading="## Reviewer 1"):
    columns = header.count("|") - 1
    table = [header, "|" + "---|" * columns] + ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(["# Response to reviewers", "", heading, "", *table]) + "\n"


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
            code = cr.main([*args, "--out", self.path("report.md")])
        report = ""
        if os.path.exists(self.path("report.md")):
            with open(self.path("report.md"), encoding="utf-8") as report_file:
                report = report_file.read()
        return code, report, stderr.getvalue()

    def check_letter(self, letter, *options):
        return self.run_main(self.write("response.md", letter),
                             "--old", self.write("old.md", "\n".join(ORIGINAL) + "\n"),
                             "--new", self.write("new.md", "\n".join(REVISED) + "\n"), *options)

    def run_rows(self, *rows):
        return self.check_letter(response_letter(rows))


class TableParsing(Base):
    def test_english_headers_any_order(self):
        letter = response_letter([("Line 9", "Explain the split.", "We added it.", "R1.1")],
                                 header="| Change made | Reviewer comment | Our response | ID |")
        rows = cr.parse_response_tables(letter.splitlines())
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0].comment_id, rows[0].comment, rows[0].response, rows[0].change),
                         ("R1.1", "Explain the split.", "We added it.", "Line 9"))

    def test_indonesian_headers(self):
        letter = response_letter([("1", "Jelaskan validasi.", "Sudah ditambahkan.", "baris 9")],
                                 header="| Nomor | Komentar Penelaah | Tanggapan | Perubahan |")
        rows = cr.parse_response_tables(letter.splitlines())
        self.assertEqual([(row.comment_id, row.change) for row in rows], [("1", "baris 9")])

    def test_reviewer_label_from_heading_above_table(self):
        first = response_letter([("1", "A point.", "Answered.", "line 9")], heading="## Reviewer 1")
        second = response_letter([("1", "Another point.", "Answered.", "line 9")],
                                 heading="### Penelaah 2")
        rows = cr.parse_response_tables((first + second).splitlines())
        self.assertEqual([row.reviewer for row in rows], ["Reviewer 1", "Penelaah 2"])

    def test_no_response_table_exit_2_names_expected_headers(self):
        code, _, stderr = self.check_letter("# Response\n\nWe thank the reviewers.\n")
        self.assertEqual(code, 2)
        self.assertIn("comment column", stderr)

    def test_no_table_or_block_message_names_both_formats(self):
        _, _, stderr = self.check_letter("# Response\n\n## Reviewer 1\n\nThank you.\n")
        self.assertIn("comment column", stderr)
        self.assertIn("**Comment**", stderr)

    def test_revised_manuscript_is_not_a_claim(self):
        code, report, _ = self.run_rows(("1", "A point.", "Addressed in the revised manuscript.", ""))
        self.assertEqual(code, 0)
        self.assertIn("names no location and does not say no change", report)


class ResponseCells(Base):
    def test_empty_response_is_heavy(self):
        code, report, _ = self.run_rows(("1", "Explain the method.", "", "line 9"))
        self.assertEqual(code, 1)
        self.assertIn("| response | heavy | no response |", report)

    def test_claimed_revision_without_location_is_heavy(self):
        code, report, _ = self.run_rows(("1", "Clarify the split.", "We have revised it.", ""))
        self.assertEqual(code, 1)
        self.assertIn("claims a change but names no location", report)

    def test_empty_change_without_claim_is_light(self):
        code, report, _ = self.run_rows(("1", "Is the split random?", "Yes, stratified.", ""))
        self.assertEqual(code, 0)
        self.assertIn("| location | light |", report)

    def test_no_change_with_reason_passes(self):
        code, report, _ = self.run_rows(
            ("1", "Use another design.", "No change: that design needs labels we do not have.",
             "No change"))
        self.assertEqual(code, 0)
        self.assertIn("No findings.", report)


class LineReferences(Base):
    def test_cited_line_changed_passes(self):
        code, report, _ = self.run_rows(("1", "Explain it.", "Revised.", f"L{CHANGED_LINE}"))
        self.assertEqual((code, "No findings." in report), (0, True))

    def test_cited_line_within_two_of_change_passes(self):
        code, report, _ = self.run_rows(("1", "Explain the split.", "Revised.", "lines 10–11"))
        self.assertEqual((code, "No findings." in report), (0, True))

    def test_cited_line_unchanged_is_heavy(self):
        code, report, _ = self.run_rows(("1", "Explain the split.", "Revised.", "line 17"))
        self.assertEqual(code, 1)
        self.assertIn("line 17 did not change", report)

    def test_cited_line_past_end_of_file_is_heavy(self):
        code, report, _ = self.run_rows(("1", "Explain the split.", "Revised.", "ll. 99-101"))
        self.assertEqual(code, 1)
        self.assertIn("lines 99-101 is past the end of the revision", report)


class QuotedPassages(Base):
    def test_quote_present_and_changed_passes(self):
        code, report, _ = self.run_rows(
            ("1", "Explain the split.", "Added.", '"with five-fold cross-validation"'))
        self.assertEqual((code, "No findings." in report), (0, True))

    def test_quote_absent_from_revision_is_heavy(self):
        code, report, _ = self.run_rows(
            ("1", "Explain the split.", "Added.", '"with ten-fold cross-validation"'))
        self.assertEqual(code, 1)
        self.assertIn("quoted text not in the revision", report)

    def test_quote_already_in_original_is_heavy(self):
        code, report, _ = self.run_rows(
            ("1", "Report accuracy.", "Added.", "“Accuracy was 0.80 on the test set”"))
        self.assertEqual(code, 1)
        self.assertIn("quoted text was already in the original", report)


class SectionReferences(Base):
    def test_section_missing_is_light(self):
        code, report, _ = self.run_rows(("1", "Add limitations.", "Added.", "§5"))
        self.assertEqual(code, 0)
        self.assertIn("section 5 not found in the revision", report)

    def test_section_unchanged_is_heavy(self):
        for cited in ("Section 3", "Results"):
            code, report, _ = self.run_rows(("1", "Report accuracy.", "Revised.", cited))
            self.assertEqual(code, 1, cited)
            self.assertIn(f"section {cited.removeprefix('Section ')} unchanged", report)


class ReviewerComments(Base):
    def check_comments(self, comments, rows):
        return self.check_letter(response_letter(rows), "--comments",
                                 self.write("comments.md", comments))

    def test_comment_matched_by_id(self):
        comments = ("## Reviewer 1\n\n1. Please explain the validation scheme.\n"
                    "2. Report confidence intervals\n   for every metric.\n")
        rows = [("1", "Validation.", "Added.", "line 9"),
                ("2", "Intervals.", "Not added: the test set is fixed.", "No change")]
        code, report, _ = self.check_comments(comments, rows)
        self.assertEqual(code, 0)
        self.assertIn("Reviewer comments: 2.", report)
        self.assertNotIn("not answered", report)

    def test_comment_matched_by_word_overlap(self):
        comments = "- The validation scheme needs explanation in the methods.\n"
        rows = [("", "The validation scheme needs explanation.", "Added.", "line 9")]
        code, report, _ = self.check_comments(comments, rows)
        self.assertEqual(code, 0)
        self.assertNotIn("not answered", report)

    def test_unmatched_comment_is_heavy(self):
        comments = ("- The validation scheme needs explanation.\n"
                    "- Discuss the clinical relevance of the decision threshold.\n")
        rows = [("", "The validation scheme needs explanation.", "Added.", "line 9")]
        code, report, _ = self.check_comments(comments, rows)
        self.assertEqual(code, 1)
        self.assertIn("reviewer comment not answered: Discuss the clinical relevance", report)


def comment_block(heading, *labelled):
    lines = [heading, ""]
    for label, text in labelled:
        lines += [label, "", text, ""]
    return lines


def block_letter(*blocks, reviewer_heading="## Reviewer 1"):
    lines = ["# Response to reviewers", "", reviewer_heading, ""]
    for block in blocks:
        lines += block
    return "\n".join(lines) + "\n"


def answered(heading, response, change=None):
    labelled = [("**Comment**", "Explain the validation."), ("**Response**", response)]
    if change is not None:
        labelled.append(("**Change**", change))
    return comment_block(heading, *labelled)


class BlockParsing(Base):
    def test_english_labels(self):
        letter = block_letter(answered("### R1.1", "We added it.", "Line 9"))
        rows = cr.parse_response_blocks(letter.splitlines())
        self.assertEqual([tuple(row) for row in rows],
                         [("Reviewer 1", 1, "R1.1", "Explain the validation.", "We added it.",
                           "Line 9")])

    def test_indonesian_labels_with_colons(self):
        block = ["### Komentar 1", "**Komentar:** Jelaskan validasi.", "**Tanggapan**:",
                 "Sudah ditambahkan.", "**Lokasi:** baris 9"]
        rows = cr.parse_response_blocks(block_letter(block, reviewer_heading="## Penelaah 1")
                                        .splitlines())
        self.assertEqual([(row.reviewer, row.comment, row.response, row.change) for row in rows],
                         [("Penelaah 1", "Jelaskan validasi.", "Sudah ditambahkan.", "baris 9")])

    def test_reviewer_comment_and_reply_labels(self):
        block = comment_block("## Reviewer 2 – Comment 3", ("**Reviewer comment:**", "A point."),
                              ("**Reply:**", "Answered."))
        rows = cr.parse_response_blocks(block_letter(block).splitlines())
        self.assertEqual([(row.reviewer, row.comment_id, row.change) for row in rows],
                         [("Reviewer 2", "Reviewer 2 – Comment 3", None)])

    def test_reviewer_letter_and_editor_headings(self):
        letter = (block_letter(answered("### E1", "Thank you."), reviewer_heading="## E | Editor")
                  + block_letter(answered("### A1", "Thank you."),
                                 reviewer_heading="## A | Reviewer A"))
        rows = cr.parse_response_blocks(letter.splitlines())
        self.assertEqual([(row.reviewer, row.comment_id) for row in rows],
                         [("Editor", "E1"), ("Reviewer A", "A1")])

    def test_editorial_note_lines_ignored(self):
        block = ["> **Comment**", "> drafting note", "### 1", "**Comment**", "A point.",
                 "**Response**", "> not sent to the journal", "Answered."]
        rows = cr.parse_response_blocks(block_letter(block).splitlines())
        self.assertEqual([(row.comment_id, row.response) for row in rows], [("1", "Answered.")])

    def test_heading_without_comment_label_is_not_a_block(self):
        letter = block_letter(["### Closing remarks", "", "We thank the reviewers."])
        self.assertEqual(cr.parse_response_blocks(letter.splitlines()), [])

    def test_mixed_table_and_block_letter(self):
        letter = (response_letter([("1", "Explain the split.", "Revised.", "line 9")])
                  + block_letter(answered("### 1", "Added.", "line 9"),
                                 reviewer_heading="## Reviewer 2"))
        code, report, _ = self.check_letter(letter)
        self.assertEqual(code, 0)
        self.assertIn("Response rows: 2.", report)


class BlockChecks(Base):
    def check_blocks(self, *blocks):
        return self.check_letter(block_letter(*blocks))

    def test_missing_response_label_is_heavy(self):
        code, report, _ = self.check_blocks(comment_block("### 1", ("**Comment**", "A point.")))
        self.assertEqual(code, 1)
        self.assertIn("| response | heavy | no response |", report)

    def test_change_label_checked_like_change_cell(self):
        code, report, _ = self.check_blocks(answered("### 1", "Revised.", "line 17"))
        self.assertEqual(code, 1)
        self.assertIn("line 17 did not change", report)

    def test_location_from_response_text(self):
        code, report, _ = self.check_blocks(
            answered("### 1", 'Section 2 now reads: "with five-fold cross-validation".'))
        self.assertEqual((code, "No findings." in report), (0, True))

    def test_unchanged_section_in_response_is_heavy(self):
        code, report, _ = self.check_blocks(answered("### 1", "Section 3 now explains it."))
        self.assertEqual(code, 1)
        self.assertIn("| section | heavy | section 3 unchanged |", report)

    def test_heading_name_in_prose_resolves_to_heading(self):
        code, report, _ = self.check_blocks(answered("### 1", "The Methods now name the scheme."))
        self.assertEqual((code, "No findings." in report), (0, True))

    def test_unchanged_heading_name_in_prose_is_light(self):
        code, report, _ = self.check_blocks(answered("### 1", "The Discussion now covers it."))
        self.assertEqual(code, 0)
        self.assertIn("| section | light | section Discussion unchanged |", report)

    def test_response_stating_no_change_softens_locations(self):
        code, report, _ = self.check_blocks(answered("### 1", "This is stated in Section 3."))
        self.assertEqual(code, 0)
        self.assertIn("| section | light | section 3 unchanged |", report)

    def test_claim_without_location_in_response_is_heavy(self):
        code, report, _ = self.check_blocks(answered("### 1", "We have revised it."))
        self.assertEqual(code, 1)
        self.assertIn("claims a change but names no location", report)

    def test_no_change_with_reason_in_response_passes(self):
        code, report, _ = self.check_blocks(
            answered("### 1", "No change: that design needs labels we do not have."))
        self.assertEqual((code, "No findings." in report), (0, True))

    def test_block_id_matches_comment_id(self):
        comments = "## Reviewer A\n\nA1. Unrelated wording here.\nA2. Discuss the threshold.\n"
        letter = block_letter(answered("### A1", "Added.", "line 9"),
                              reviewer_heading="## A | Reviewer A")
        code, report, _ = self.check_letter(letter, "--comments",
                                            self.write("comments.md", comments))
        self.assertEqual(code, 1)
        self.assertIn("Heavy findings: 1.", report)
        self.assertIn("not answered: Discuss the threshold", report)


class ParagraphAnchors(Base):
    def test_anchor_of_changed_paragraph_passes(self):
        code, report, _ = self.run_rows(
            ("1", "Explain it.", "Added.", 'paragraph beginning "We used method A"'))
        self.assertEqual((code, "No findings." in report), (0, True))

    def test_anchor_of_unchanged_paragraph_is_heavy(self):
        code, report, _ = self.run_rows(
            ("1", "Explain it.", "Added.", 'paragraph beginning "Accuracy was 0.80"'))
        self.assertEqual(code, 1)
        self.assertIn('paragraph "Accuracy was 0.80" did not change', report)

    def test_anchor_absent_is_heavy(self):
        code, report, _ = self.run_rows(
            ("1", "Explain it.", "Added.", 'the paragraph headed "Validation scheme"'))
        self.assertEqual(code, 1)
        self.assertIn("paragraph anchor not in the revision", report)


class ExitCodes(Base):
    def test_clean_letter_exit_0(self):
        code, report, _ = self.run_rows(("1", "Explain the split.", "Revised.", "line 9"))
        self.assertEqual(code, 0)
        self.assertIn("Heavy findings: 0. Light findings: 0.", report)

    def test_heavy_finding_exit_1(self):
        code, report, _ = self.run_rows(("1", "Explain the split.", "Revised.", "line 17"))
        self.assertEqual(code, 1)
        self.assertIn("Heavy findings: 1.", report)

    def test_missing_file_exit_2(self):
        new = self.write("new.md", "\n".join(REVISED) + "\n")
        code, report, stderr = self.run_main(self.path("absent.md"), "--old", new, "--new", new)
        self.assertEqual((code, report), (2, ""))
        self.assertIn("absent.md", stderr)

    def test_undecodable_file_exit_2(self):
        with open(self.path("response.md"), "wb") as binary_file:
            binary_file.write(b"| Comment | Response | Change |\n\xff\xfe\x00")
        new = self.write("new.md", "\n".join(REVISED) + "\n")
        code, report, stderr = self.run_main(self.path("response.md"), "--old", new, "--new", new)
        self.assertEqual((code, report), (2, ""))
        self.assertIn("response.md", stderr)

    def test_unwritable_output_exit_2(self):
        letter = response_letter([("1", "A point.", "Revised.", "line 9")])
        response = self.write("response.md", letter)
        new = self.write("new.md", "\n".join(REVISED) + "\n")
        stderr = io.StringIO()
        with redirect_stderr(stderr), redirect_stdout(io.StringIO()):
            code = cr.main([response, "--old", new, "--new", new, "--out", self.workdir.name])
        self.assertEqual(code, 2)
        self.assertIn("error", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
