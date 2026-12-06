"""Tests for manuscript-review/scripts/calibration: planting known defects in a copy of a manuscript
(plant_defects.py) and scoring how many the consolidated panel caught (score_planted.py). Standard
library only.

    python -m unittest discover tests
"""

import json
import os
import random
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REVIEW = os.path.join(ROOT, "plugins", "academic-writing", "skills", "manuscript-review", "scripts")
PLANT = os.path.join(REVIEW, "calibration", "plant_defects.py")
SCORE = os.path.join(REVIEW, "calibration", "score_planted.py")
sys.path.insert(0, REVIEW)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calibration  # noqa: E402
import test_manuscript_review as review_fixtures  # noqa: E402
from calibration import plant_defects  # noqa: E402
from calibration.cacat.unsupported_generalisation import KALIMAT_UMUM  # noqa: E402

run, finding, role_file = review_fixtures.run, review_fixtures.finding, review_fixtures.role_file

MANUSCRIPT = """# Rhythm classifiers under a shifted label

## Abstract

We trained a classifier on 120 patients.
It reached an F1 of 0.81 on held-out wards.
A per-ward label may improve triage.

## 2. Methods

We enrolled n = 120 patients from two wards.
Signals were normalised per recording before
feature selection.

Models were trained for ten epochs.

## 3. Results

The model reached an F1 of 0.81 on 120 patients.
Accuracy was higher in the second ward.
The difference was significant (p = 0.03).

## 4. Discussion

These results suggest that label shift matters.

## 5. Conclusion

A per-ward label could improve transfer
between hospitals.

Future work will test more wards.

## References

Smith J (2020) A study. J Test 1:1-2
"""
LINES = MANUSCRIPT.splitlines()
WITHOUT_CONCLUSION = MANUSCRIPT.split("## 5. Conclusion")[0] + "## References\n\nSmith J (2020) A study.\n"
LEAKAGE_STATED = MANUSCRIPT.replace(
    "Models were trained for ten epochs.",
    "The scaler was fitted on the entire dataset before the train-test split.")


def plant(kind, text=MANUSCRIPT, seed=1):
    return calibration.tanam_cacat(text.splitlines(), [kind], 1, random.Random(seed))


def only_defect(result):
    (_, defect), = result.tanaman
    return defect


class Planting(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ms = self.write("paper.md", MANUSCRIPT)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, name, text):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def plant_cli(self, *args, src=None):
        return run(PLANT, src or self.ms, *args)

    def read_output(self, folder):
        with open(os.path.join(folder, "key.json"), encoding="utf-8") as f:
            key = json.load(f)
        with open(os.path.join(folder, "manuscript.md"), encoding="utf-8") as f:
            return key, f.read().splitlines()

    def test_number_mismatch_changes_abstract_copy_only(self):
        result = plant("number_mismatch")
        defect = only_defect(result)
        self.assertEqual((defect.no, defect.seksi), (6, "abstract"))
        changed = result.baris[5].split("F1 of ")[1].split(" ")[0]
        self.assertNotEqual(changed, "0.81")
        self.assertEqual(len(changed), 4)
        self.assertIn(abs(round((float(changed) - 0.81) * 100)), range(3, 9))
        self.assertIn("0.81", result.baris[18])

    def test_direction_flip_swaps_comparative_in_results(self):
        defect = only_defect(plant("direction_flip"))
        self.assertEqual((defect.no, defect.seksi), (20, "result"))
        self.assertEqual(defect.baris_baru, "Accuracy was lower in the second ward.")
        self.assertEqual(defect.sebelum, "Accuracy was higher in the second")

    def test_overclaim_replaces_hedge_with_strong_form(self):
        expected = {7: "A per-ward label improves triage.",
                    25: "These results demonstrate that label shift matters.",
                    29: "A per-ward label will improve transfer"}
        seen = set()
        for seed in range(1, 15):
            defect = only_defect(plant("overclaim", seed=seed))
            self.assertEqual(defect.baris_baru, expected[defect.no])
            seen.add(defect.no)
        self.assertEqual(seen, set(expected))

    def test_leakage_appends_sentence_to_methods_paragraph(self):
        defect = only_defect(plant("leakage"))
        self.assertEqual((defect.no, defect.seksi, defect.sebelum), (13, "method", ""))
        self.assertTrue(defect.baris_baru.startswith("feature selection. Feature scaling"))
        self.assertTrue(defect.baris_baru.endswith(defect.sesudah))

    def test_leakage_not_planted_when_sentence_exists(self):
        result = plant("leakage", text=LEAKAGE_STATED)
        self.assertEqual(result.tanaman, [])
        self.assertEqual(result.tanpa_situs, ["leakage"])

    def test_unsupported_generalisation_appends_to_first_conclusion_paragraph(self):
        defect = only_defect(plant("unsupported_generalisation"))
        self.assertEqual((defect.no, defect.seksi), (30, "conclusion"))
        self.assertEqual(defect.baris_baru, "between hospitals. " + defect.sesudah)

    def test_sample_size_mismatch_changes_results_occurrence(self):
        result = plant("sample_size_mismatch")
        defect = only_defect(result)
        self.assertEqual((defect.no, defect.seksi), (19, "result"))
        size = int(result.baris[18].split(" on ")[1].split(" ")[0])
        self.assertTrue(128 <= size <= 138, size)
        self.assertEqual(result.baris[10], LINES[10])

    def test_p_value_inconsistent_keeps_significance_wording(self):
        defect = only_defect(plant("p_value_inconsistent"))
        self.assertEqual(defect.no, 21)
        self.assertEqual(defect.baris_baru, "The difference was significant (p = 0.21).")

    def test_key_line_points_at_planted_text(self):
        out = os.path.join(self.tmp, "run1")
        r = self.plant_cli("--out", out, "--count", "7")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        key, planted = self.read_output(out)
        self.assertEqual(len(key["defects"]), 7)
        self.assertEqual(key["source"], os.path.abspath(self.ms))
        self.assertEqual([d["id"] for d in key["defects"]], [f"D{i}" for i in range(1, 8)])
        self.assertEqual([d["line"] for d in key["defects"]], sorted(d["line"] for d in key["defects"]))
        self.assertEqual(len(planted), len(LINES))
        for d in key["defects"]:
            self.assertIn(d["after"], planted[d["line"] - 1], d)
            self.assertIn(d["before"], LINES[d["line"] - 1], d)
        self.assertIn(f"Run the panel on {os.path.join(out, 'manuscript.md')} from a workspace "
                      "that does not contain key.json.", r.stdout)

    def test_same_seed_plants_the_same_defects(self):
        outputs = []
        for name in ("a", "b"):
            out = os.path.join(self.tmp, name)
            self.assertEqual(self.plant_cli("--out", out, "--seed", "3", "--count", "4").returncode, 0)
            outputs.append(self.read_output(out))
        self.assertEqual(outputs[0], outputs[1])

    def test_count_limits_planted_defects(self):
        out = os.path.join(self.tmp, "run1")
        r = self.plant_cli("--out", out, "--count", "2")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.read_output(out)[0]["defects"]), 2)
        self.assertNotIn("no site for", r.stdout)

    def test_type_without_site_is_listed(self):
        src = self.write("short.md", WITHOUT_CONCLUSION)
        out = os.path.join(self.tmp, "run1")
        r = self.plant_cli("--out", out, "--types", "unsupported_generalisation,direction_flip", src=src)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("no site for: unsupported_generalisation", r.stdout)
        self.assertEqual([d["type"] for d in self.read_output(out)[0]["defects"]], ["direction_flip"])

    def test_no_site_at_all_is_usage_error(self):
        src = self.write("short.md", WITHOUT_CONCLUSION)
        out = os.path.join(self.tmp, "run1")
        r = self.plant_cli("--out", out, "--types", "unsupported_generalisation", src=src)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1)
        self.assertIn("no defect could be planted", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(out, "key.json")))

    def test_unknown_type_is_usage_error(self):
        r = self.plant_cli("--out", os.path.join(self.tmp, "run1"), "--types", "overclaim,typo")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1)
        self.assertIn("unknown defect type(s): typo", r.stderr)

    def assert_usage_error(self, r, expected):
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1, r.stderr)
        self.assertIn(expected, r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_refuses_folder_holding_key(self):
        out = os.path.join(self.tmp, "run1")
        self.assertEqual(self.plant_cli("--out", out).returncode, 0)
        self.assert_usage_error(self.plant_cli("--out", out, "--seed", "2"), "already holds key.json")

    def test_refuses_folder_inside_review_workspace(self):
        ws = os.path.join(self.tmp, "review")
        prepared = run(os.path.join(REVIEW, "prepare_review.py"), self.ms, "--out", ws)
        self.assertEqual(prepared.returncode, 0, prepared.stdout + prepared.stderr)
        for out in (ws, os.path.join(ws, "planted")):
            self.assert_usage_error(self.plant_cli("--out", out), "inside the review workspace")
        self.assertFalse(os.path.exists(os.path.join(ws, "planted")))

    def test_missing_manuscript_is_usage_error(self):
        r = self.plant_cli("--out", os.path.join(self.tmp, "run1"),
                           src=os.path.join(self.tmp, "absent.md"))
        self.assert_usage_error(r, "cannot read the manuscript")
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "run1")))

    def test_undecodable_manuscript_is_usage_error(self):
        src = os.path.join(self.tmp, "latin1.md")
        with open(src, "wb") as f:
            f.write("## Abstract\n\nCafé résumé 0.81.\n".encode("latin-1"))
        self.assert_usage_error(self.plant_cli("--out", os.path.join(self.tmp, "run1"), src=src),
                                "cannot read the manuscript")

    def test_zero_count_is_usage_error(self):
        r = self.plant_cli("--out", os.path.join(self.tmp, "run1"), "--count", "0")
        self.assert_usage_error(r, "--count must be at least 1")

    def test_output_folder_that_is_a_file_is_usage_error(self):
        out = self.write("run1", "not a folder")
        self.assert_usage_error(self.plant_cli("--out", out), "cannot write")

    def test_unwritable_planted_copy_is_usage_error(self):
        out = os.path.join(self.tmp, "run1")
        os.makedirs(os.path.join(out, "manuscript.md"))
        self.assert_usage_error(self.plant_cli("--out", out), "cannot write")
        self.assertFalse(os.path.exists(os.path.join(out, "key.json")))

    def test_no_site_raises_domain_error(self):
        argumen = plant_defects.Argumen(self.write("short.md", WITHOUT_CONCLUSION),
                                        os.path.join(self.tmp, "run1"), 1, 1,
                                        ["unsupported_generalisation"])
        with self.assertRaises(calibration.TakTertanam):
            plant_defects.jalankan(argumen)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "run1")))


THREE_TYPES = "number_mismatch,leakage,unsupported_generalisation"
NEAR_ABSTRACT_NUMBER = "We trained a classifier on 120"
LEAKAGE_QUOTE = "fitted on the full dataset before it was split"
FAR_FROM_EVERY_DEFECT = "Accuracy was higher in the second ward."


class Scoring(unittest.TestCase):
    setUp, tearDown, write = Planting.setUp, Planting.tearDown, Planting.write

    def planted_workspace(self):
        plant_dir, ws = os.path.join(self.tmp, "planted"), os.path.join(self.tmp, "review")
        r = run(PLANT, self.ms, "--out", plant_dir, "--types", THREE_TYPES, "--count", "3")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        prepared = run(os.path.join(REVIEW, "prepare_review.py"),
                       os.path.join(plant_dir, "manuscript.md"), "--out", ws)
        self.assertEqual(prepared.returncode, 0, prepared.stdout + prepared.stderr)
        return os.path.join(plant_dir, "key.json"), ws

    def score(self, findings_by_role, *args):
        key, ws = self.planted_workspace()
        for role, findings in findings_by_role.items():
            role_file(ws, role, findings)
        run(os.path.join(REVIEW, "consolidate_review.py"), ws)
        report = os.path.join(self.tmp, "score.md")
        r = run(SCORE, key, ws, "--out", report, *args)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(report, encoding="utf-8") as f:
            return r, f.read()

    def two_of_three(self):
        return self.score({
            "editor": [finding("Sample described loosely", NEAR_ABSTRACT_NUMBER, line=5)],
            "methods": [finding("Preprocessing order", LEAKAGE_QUOTE, severity="minor", line=13)],
            "presentation": [finding("Vague comparison", FAR_FROM_EVERY_DEFECT, line=20)],
        })

    def test_two_of_three_detected_by_line_window_and_by_quote(self):
        r, report = self.two_of_three()
        self.assertIn("# Panel calibration: 2/3 planted defects detected", report)
        self.assertIn("2/3 planted defects detected; report: ", r.stdout)
        rows = {line.split(" | ")[1]: line for line in report.splitlines() if line.startswith("| D")}
        self.assertIn("| yes | editor | major |", rows["number_mismatch"])
        self.assertIn("| yes | methods | minor |", rows["leakage"])
        self.assertIn("| no | - | - |", rows["unsupported_generalisation"])

    def test_hit_by_quote_alone_or_by_line_alone(self):
        defect = {"line": 13, "before": "",
                  "after": "Feature scaling and feature selection were fitted on the full dataset"}
        by_quote = {"line": 40, "quote": "were **fitted on the full** data"}
        by_line = {"line": 15, "quote": "Models were trained for ten epochs."}
        unrelated = {"line": 40, "quote": "Accuracy was higher in the second ward."}
        self.assertTrue(calibration.mengenai(defect, by_quote, 2))
        self.assertTrue(calibration.mengenai(defect, by_line, 2))
        self.assertFalse(calibration.mengenai(defect, by_line, 1))
        self.assertFalse(calibration.mengenai(defect, unrelated, 2))
        self.assertFalse(calibration.mengenai(defect, {"line": None}, 2))

    def test_quote_sharing_only_a_word_fragment_does_not_hit(self):
        defect = {"line": 30, "before": "", "after": KALIMAT_UMUM}
        quote = {"line": 5, "quote": "We trained a classifier on 120 patients."}
        self.assertFalse(calibration.mengenai(defect, quote, 2))

    def test_quote_must_hold_a_changed_word(self):
        before, after = ("the model reached higher accuracy in the second ward",
                         "the model reached lower accuracy in the second ward")
        self.assertFalse(calibration.kutipan_bertemu("accuracy in the second ward", before, after))
        self.assertTrue(calibration.kutipan_bertemu("reached lower accuracy in the", before, after))
        self.assertFalse(calibration.kutipan_bertemu("lower accuracy", before, after))
        self.assertFalse(calibration.kutipan_bertemu("ower accuracy in the second ward", before,
                                                     after))

    def test_quote_of_each_planted_line_hits_its_defect(self):
        for kind in calibration.KATALOG:
            result = plant(kind)
            defect = only_defect(result)
            key_entry = {"line": defect.no, "before": defect.sebelum, "after": defect.sesudah}
            quote = {"line": defect.no + 10, "quote": result.baris[defect.no - 1]}
            self.assertTrue(calibration.mengenai(key_entry, quote, 2), kind)

    def assert_usage_error(self, r, expected):
        Planting.assert_usage_error(self, r, expected)

    def consolidated_workspace(self):
        key, ws = self.planted_workspace()
        run(os.path.join(REVIEW, "consolidate_review.py"), ws)
        return key, ws

    def test_malformed_keys_are_usage_errors(self):
        _, ws = self.consolidated_workspace()
        with open(os.path.join(self.tmp, "planted", "key.json"), encoding="utf-8") as f:
            good = json.load(f)
        lacking_after = dict(good, defects=[{k: v for k, v in d.items() if k != "after"}
                                            for d in good["defects"]])
        for name, content in (("not-json", "{"), ("list", "[]"), ("no-defects", '{"seed": 1}'),
                              ("lacking-after", json.dumps(lacking_after))):
            key = self.write(name + ".json", content)
            self.assert_usage_error(run(SCORE, key, ws), "not a readable key.json")

    def test_findings_final_not_an_object_is_usage_error(self):
        key, ws = self.consolidated_workspace()
        with open(os.path.join(ws, "findings_final.json"), "w", encoding="utf-8") as f:
            f.write("[]")
        self.assert_usage_error(run(SCORE, key, ws), "run consolidate_review.py on it first")

    def test_unwritable_report_is_usage_error(self):
        key, ws = self.consolidated_workspace()
        self.assert_usage_error(run(SCORE, key, ws, "--out", self.tmp), "cannot write")

    def test_detection_per_role_and_per_type(self):
        _, report = self.two_of_three()
        per_type = report.split("## Detection per type")[1].split("## Detection per role")[0]
        self.assertIn("| number_mismatch | 1/1 |", per_type)
        self.assertIn("| leakage | 1/1 |", per_type)
        self.assertIn("| unsupported_generalisation | 0/1 |", per_type)
        per_role = report.split("## Detection per role")[1].split("## Seen but under-rated")[0]
        for row in ("| editor | 1/3 |", "| methods | 1/3 |", "| domain | 0/3 |",
                    "| presentation | 0/3 |", "| devils-advocate | 0/3 |"):
            self.assertIn(row, per_role)

    def test_minor_only_hit_listed_as_under_rated(self):
        _, report = self.two_of_three()
        under_rated = report.split("## Seen but under-rated")[1]
        self.assertTrue(under_rated.startswith(" (1)"), under_rated)
        self.assertIn("leakage (L13; roles: methods)", under_rated)
        self.assertNotIn("number_mismatch", under_rated)

    def test_unconsolidated_workspace_is_usage_error(self):
        key, ws = self.planted_workspace()
        r = run(SCORE, key, ws)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1)
        self.assertIn("run consolidate_review.py on it first", r.stderr)

    def test_unreadable_key_is_usage_error(self):
        _, ws = self.planted_workspace()
        run(os.path.join(REVIEW, "consolidate_review.py"), ws)
        r = run(SCORE, os.path.join(self.tmp, "no-key.json"), ws)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1)
        self.assertIn("not a readable key.json", r.stderr)


if __name__ == "__main__":
    unittest.main()
