"""Tests for manuscript-proofreading/scripts/check_manuscript_en.py: numeric citation styles. Standard
library only.

    python -m unittest discover tests
"""

import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "plugins", "academic-writing", "skills", "manuscript-proofreading", "scripts")
sys.path.insert(0, SCRIPTS)
import check_manuscript_en as cm  # noqa: E402

NUMERIC = """# Numbered citations

## Abstract

We compare two detectors.

## 1. Introduction

Detectors were compared before [1], and in larger cohorts [2, 3]. Later work [4–5] pooled them.

## References

[1] Smith J, Doe A (2020) A study of evaluation. J Test 1:1-2
[2] Lee K (2021) Another study. J Test 2:3-4
[3] Park M (2019) A third study. J Test 3:5-6
[4] Kim S (2018) A fourth study. J Test 4:7-8
[5] Cho H (2022) A fifth study. J Test 5:9-10
"""

AUTHOR_YEAR = """# Author-year citations

## Abstract

We compare two detectors.

## 1. Introduction

Detectors were compared before (Smith et al. 2020) and pooled in two cohorts [2, 3] by Lee (2021).

## References

Smith J, Doe A (2020) A study of evaluation. J Test 1:1-2
Lee K (2021) Another study. J Test 2:3-4
Park M (2019) A study nobody cites. J Test 3:5-6
"""

OUT_OF_ORDER = ("citation [{}] first appears before [{}]: numbered styles (IEEE, Vancouver) "
                "number references in order of first citation")


def findings(text):
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "paper.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        heavy, light = cm.temukan(path)
    return [message for _, message in heavy], [message for _, message in light]


def numbered_as(entry_marker):
    return re.sub(r"^\[(\d+)\]", entry_marker, NUMERIC, flags=re.MULTILINE)


class CitationNumbers(unittest.TestCase):
    def test_ranges_and_lists_are_expanded(self):
        self.assertEqual(cm.nomor_sitasi("as shown [3–7]."), [3, 4, 5, 6, 7])
        self.assertEqual(cm.nomor_sitasi("[2, 5; 8], then [9-10] and [11−12]"), [2, 5, 8, 9, 10, 11, 12])

    def test_links_footnotes_and_figure_brackets_are_ignored(self):
        self.assertEqual(cm.nomor_sitasi("[text](https://x.org) [^1] [Figure 1] [1](u) x[2]"), [])

    def test_range_wider_than_limit_is_not_a_citation(self):
        self.assertEqual(cm.nomor_sitasi("[1–60]"), [])
        self.assertEqual(len(cm.nomor_sitasi("[1–51]")), 51)

    def test_brackets_holding_only_years_are_not_citations(self):
        self.assertEqual(cm.nomor_sitasi("[2020], [1999; 2021] and [2019–2020]"), [])
        self.assertEqual(cm.nomor_sitasi("[12] and [3, 2020]"), [12, 3, 2020])


class NumericMode(unittest.TestCase):
    def test_citation_without_entry_is_heavy(self):
        heavy, _ = findings(NUMERIC.replace("[4–5]", "[4–6]"))
        self.assertIn("citation [6] has no entry in References", heavy)

    def test_entry_never_cited_is_heavy(self):
        heavy, _ = findings(NUMERIC + "[6] Extra K (2017) Unused. J Test 6:1-2\n")
        self.assertIn("reference entry [6] never cited", heavy)

    def test_out_of_order_first_use_is_light(self):
        swapped = NUMERIC.replace("before [1], and in larger cohorts [2, 3]",
                                  "before [2], and in larger cohorts [1, 3]")
        heavy, light = findings(swapped)
        self.assertEqual(heavy, [])
        self.assertEqual([m for m in light if m.startswith("citation [")], [OUT_OF_ORDER.format(2, 1)])

    def test_bracketed_year_is_not_a_missing_citation(self):
        heavy, _ = findings(NUMERIC.replace("pooled them.", "pooled them, as reviewed in [2020]."))
        self.assertEqual(heavy, [])

    def test_narrative_author_year_gives_no_author_year_finding(self):
        heavy, _ = findings(NUMERIC.replace("Later work [4–5]", "Smith et al. (2020) [3] and later work [4–5]"))
        self.assertEqual(heavy, [])

    def test_numbered_list_gives_no_author_year_never_cited_noise(self):
        for marker in (r"[\1]", r"\1.", r"\1)"):
            with self.subTest(entry=marker):
                heavy, light = findings(numbered_as(marker))
                self.assertEqual(heavy, [])
                self.assertFalse(any(m.startswith("citation [") for m in light))


class AuthorYearMode(unittest.TestCase):
    def test_author_year_manuscript_gets_no_numeric_findings(self):
        heavy, light = findings(AUTHOR_YEAR)
        self.assertTrue(any(m.startswith("reference entry never cited: Park") for m in heavy))
        numeric = [m for m in heavy + light if m.startswith(("citation [", "reference entry ["))]
        self.assertEqual(numeric, [])


if __name__ == "__main__":
    unittest.main()
