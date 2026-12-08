"""Tests for the panel stability controls in manuscript-review/scripts/calibration: whether a
rewrite is presentation-only (check_rewrite.py) and whether two panel reviews held still
(compare_panels.py). Workspaces are written directly (findings_final.json, meta.json); the panel
never runs. Standard library only.

    python -m unittest discover tests
"""

import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REVIEW = os.path.join(ROOT, "plugins", "academic-writing", "skills", "manuscript-review", "scripts")
CHECK = os.path.join(REVIEW, "calibration", "check_rewrite.py")
COMPARE = os.path.join(REVIEW, "calibration", "compare_panels.py")
sys.path.insert(0, REVIEW)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_manuscript_review as review_fixtures  # noqa: E402
from claim_strength import RAGU, hitung_istilah, istilah  # noqa: E402
from decision_rules import FULL_PANEL  # noqa: E402
from review_schema import DIMENSIONS  # noqa: E402

run = review_fixtures.run

REFERENCES = """## References

1. Brown A, Lee K. Label shift in clinical data. J Clin Inform. 2018;4:10-20.
2. Jones P, Smith R, Wu T. Recalibration of rhythm classifiers. Physiol Meas. 2019;40:1-9.
3. Smith J. A study of ward labels. J Test. 2020;1:1-2.
"""
TABLE = """| Ward | Patients | F1 |
|---|---|---|
| A | 60 | 0.84 |
| B | 60 | 0.78 |"""
ORIGINAL = f"""# Rhythm classifiers under a shifted label

## Abstract

We trained a classifier on 120 patients from two wards. It reached an F1 of 0.81, and a per-ward
label may improve triage (Smith, 2020).

## 1. Introduction

Label shift between wards is common [1]. Earlier work suggests that recalibration helps (Jones et
al., 2019).

## 2. Methods

We enrolled 120 patients and held out 25% of the recordings for testing.

{TABLE}

## 3. Results

The model reached an F1 of 0.81 on held-out wards. Accuracy was clearly higher in ward A.

## 4. Discussion

These results show that label shift could matter for transfer between hospitals.

{REFERENCES}"""
FAITHFUL_REWRITE = f"""# Rhythm classifiers under a shifted label

## Abstract

A classifier was trained on 120 patients drawn from two wards. Its F1 was 0.81. Triage may improve
with a per-ward label (Smith, 2020).

## 1. Introduction

Wards often differ in their label distributions [1]. Recalibration helps, as earlier work suggests
(Jones et al., 2019).

## 2. Methods

Of the recordings from the 120 enrolled patients, 25% were held out for testing.

{TABLE}

## 3. Results

On held-out wards the model's F1 was 0.81. Ward A clearly had the higher accuracy.

## 4. Discussion

Transfer between hospitals could depend on label shift, as these results show.

{REFERENCES}"""
PADDING = ("The wards were busy and the nurses kept careful notes on every recording during the "
           "long winter months of data collection.")
SHA = {"repeat": ("a" * 64, "a" * 64), "rewrite": ("a" * 64, "b" * 64)}


def consolidated(**changes):
    """A findings_final.json for a full panel, READY, with `changes` applied."""
    final = {"decision": "Minor revision", "ready": True,
             "desk_decision": {"verdict": "send_to_review"},
             "scores": {d: {"median": 3, "min": 3, "max": 4} for d in DIMENSIONS},
             "clusters": [{"severity": "major", "late": False}],
             "roles_run": list(FULL_PANEL)}
    return {**final, **changes}


def without(mapping, key):
    return {k: v for k, v in mapping.items() if k != key}


def with_median(dimension, median):
    scores = consolidated()["scores"]
    return {**scores, dimension: {"median": median, "min": median, "max": median}}


def write_workspace(folder, final, sha256):
    os.makedirs(folder, exist_ok=True)
    for name, content in (("findings_final.json", final), ("meta.json", {"sha256": sha256})):
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            json.dump(content, f)
    return folder


class RewriteCheck(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def check(self, rewrite, *args, original=ORIGINAL):
        return run(CHECK, self.write("original.md", original), self.write("rewrite.md", rewrite),
                   *args)

    def check_json(self, rewrite, original=ORIGINAL):
        """(exit status, {failing check: details}, light findings) of a --json run."""
        out = os.path.join(self.dir, "check.json")
        r = self.check(rewrite, "--json", out, original=original)
        with open(out, encoding="utf-8") as f:
            report = json.load(f)
        failing = {c["check"]: c["details"] for c in report["checks"] if not c["passed"]}
        return r.returncode, failing, report["light"]

    def assert_fails_only(self, rewrite, check, *expected):
        status, failing, _ = self.check_json(rewrite)
        self.assertEqual(status, 1)
        self.assertIn(check, failing)
        for text in expected:
            self.assertTrue(any(text in detail for detail in failing[check]), failing)
        return failing

    def test_faithful_rewrite_passes(self):
        r = self.check(FAITHFUL_REWRITE)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(r.stdout.startswith("# Presentation-only rewrite check: PASS"))
        self.assertIn("## Light findings (0)", r.stdout)

    def test_lost_number_fails(self):
        failing = self.assert_fails_only(FAITHFUL_REWRITE.replace(" Its F1 was 0.81.", ""),
                                         "numbers", "only in the original: 0.81 (L")
        self.assertEqual(list(failing), ["numbers"])

    def test_changed_number_fails(self):
        self.assert_fails_only(FAITHFUL_REWRITE.replace("25%", "20%"), "numbers",
                               "only in the original: 25%", "only in the rewrite: 20%")

    def test_dropped_citation_fails(self):
        failing = self.assert_fails_only(FAITHFUL_REWRITE.replace(" [1].", "."), "citations",
                                         "only in the original: [1]")
        self.assertEqual(list(failing), ["citations"])

    def test_added_reference_fails(self):
        extra = "4. Wu T. Another paper on ward labels. J Test. 2021;2:3-4.\n"
        failing = self.assert_fails_only(FAITHFUL_REWRITE + extra, "references",
                                         "only in the rewrite: Wu T. Another paper")
        self.assertEqual(list(failing), ["references"])

    def test_changed_table_cell_fails(self):
        self.assert_fails_only(FAITHFUL_REWRITE.replace("| A | 60 | 0.84 |", "| A | 60 | 0.85 |"),
                               "tables", "only in the original: | A | 60 | 0.84 |",
                               "only in the rewrite: | A | 60 | 0.85 |")

    def test_renamed_heading_fails(self):
        failing = self.assert_fails_only(
            FAITHFUL_REWRITE.replace("## 4. Discussion", "## 4. Interpretation"), "headings",
            "only in the original: ## 4. Discussion", "only in the rewrite: ## 4. Interpretation")
        self.assertEqual(list(failing), ["headings"])

    def test_reordered_headings_fail(self):
        swapped = FAITHFUL_REWRITE.replace("## 3. Results", "## X").replace(
            "## 4. Discussion", "## 3. Results").replace("## X", "## 4. Discussion")
        self.assert_fails_only(swapped, "headings", "the same headings in a different order")

    def test_dropped_hedge_fails(self):
        failing = self.assert_fails_only(
            FAITHFUL_REWRITE.replace("Triage may improve", "Triage improves"), "claim strength",
            "hedges 3 -> 2 (may 1 -> 0)")
        self.assertEqual(list(failing), ["claim strength"])

    def test_near_identical_rewrite_is_light_too_close(self):
        near = ORIGINAL.replace("Label shift between wards is common [1].",
                                "Wards often differ in their labels [1].")
        status, failing, light = self.check_json(near)
        self.assertEqual((status, failing), (0, {}))
        self.assertEqual(len(light), 1)
        self.assertTrue(light[0].startswith("too close: only 12% of the rewrite's 8 body"), light)

    def test_length_change_is_light(self):
        longer = FAITHFUL_REWRITE.replace("as these results show.",
                                          f"as these results show. {PADDING}")
        status, failing, light = self.check_json(longer)
        self.assertEqual((status, failing), (0, {}))
        self.assertEqual(len(light), 1)
        self.assertTrue(light[0].startswith("length: the rewrite's body has 104 words against 84"),
                        light)

    def test_manuscripts_without_reference_list_pass(self):
        status, failing, _ = self.check_json(FAITHFUL_REWRITE.replace(REFERENCES, ""),
                                             original=ORIGINAL.replace(REFERENCES, ""))
        self.assertEqual((status, failing), (0, {}))

    def test_unreadable_file_is_usage_error(self):
        r = run(CHECK, self.write("original.md", ORIGINAL), os.path.join(self.dir, "absent.md"))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1, r.stderr)
        self.assertIn("cannot read the manuscript", r.stderr)

    def test_unwritable_report_is_usage_error_and_removes_written_json(self):
        out_json = os.path.join(self.dir, "check.json")
        r = self.check(FAITHFUL_REWRITE, "--json", out_json,
                       "--out", os.path.join(self.dir, "absent", "check.md"))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1, r.stderr)
        self.assertIn("check_rewrite: cannot write", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertFalse(os.path.exists(out_json))

    def test_missing_argument_prints_usage(self):
        r = run(CHECK, self.write("original.md", ORIGINAL))
        self.assertEqual(r.returncode, 2)
        self.assertIn("Usage:", r.stdout)

    def test_json_shape(self):
        out = os.path.join(self.dir, "check.json")
        r = self.check(FAITHFUL_REWRITE.replace("25%", "20%"), "--json", out)
        with open(out, encoding="utf-8") as f:
            report = json.load(f)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(set(report), {"pass", "checks", "light"})
        self.assertFalse(report["pass"])
        self.assertEqual([c["check"] for c in report["checks"]],
                         ["numbers", "citations", "references", "tables", "headings",
                          "claim strength"])
        self.assertEqual(set(report["checks"][0]), {"check", "passed", "details"})

    def test_out_writes_report_and_prints_one_line(self):
        out = os.path.join(self.dir, "check.md")
        r = self.check(FAITHFUL_REWRITE.replace("25%", "20%"), "--out", out)
        with open(out, encoding="utf-8") as f:
            report = f.read()
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout.strip(), f"presentation-only rewrite check: FAIL; report: {out}")
        self.assertTrue(report.startswith("# Presentation-only rewrite check: FAIL"))
        self.assertIn("| numbers | FAIL | 2 difference(s), listed below |", report)
        self.assertIn("## Numbers\n\n- only in the original: 25% (L", report)

    def test_term_counts_keep_istilah_as_their_key_set(self):
        text = "It may help; it may not. Results suggest a gain."
        self.assertEqual(hitung_istilah(text, RAGU), {"may": 2, "suggest": 1})
        self.assertEqual(istilah(text, RAGU), {"may", "suggest"})


class PanelComparison(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def workspaces(self, baseline, control, shas):
        return [write_workspace(os.path.join(self.dir, name), final, sha)
                for name, final, sha in zip(("baseline", "control"), (baseline, control), shas)]

    def compare(self, baseline, control, *args, kind="repeat"):
        return run(COMPARE, *self.workspaces(baseline, control, SHA[kind]), "--kind", kind, *args)

    def stability(self, control, kind="repeat"):
        """The --json result of comparing `control` with a baseline of consolidated()."""
        out = os.path.join(self.dir, "stability.json")
        r = self.compare(consolidated(), control, "--json", out, kind=kind)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(out, encoding="utf-8") as f:
            return json.load(f)

    def assert_usage_error(self, r, expected):
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1, r.stderr)
        self.assertIn(expected, r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_identical_finals_are_stable(self):
        for kind in SHA:
            result = self.stability(consolidated(), kind)
            self.assertEqual((result["verdict"], result["reasons"]), ("STABLE", []))

    def test_decision_change_moves(self):
        result = self.stability(consolidated(decision="Major revision"))
        self.assertEqual(result["verdict"], "MOVED")
        self.assertEqual(result["reasons"], ["decision: Minor revision -> Major revision"])

    def test_readiness_change_moves(self):
        result = self.stability(consolidated(ready=False))
        self.assertEqual(result["reasons"], ["readiness: READY -> NOT READY"])

    def test_desk_verdict_change_moves(self):
        result = self.stability(consolidated(desk_decision={"verdict": "desk_reject"}))
        self.assertEqual(result["reasons"], ["desk verdict: send_to_review -> desk_reject"])

    def test_significance_drop_moves_for_both_kinds(self):
        for kind in SHA:
            result = self.stability(consolidated(scores=with_median("significance", 2)), kind)
            self.assertEqual(result["verdict"], "MOVED", kind)
            self.assertEqual(result["reasons"], ["significance median: 3 -> 2 (-1)"])

    def test_half_point_median_change_is_stable(self):
        result = self.stability(consolidated(scores=with_median("rigour", 2.5)))
        self.assertEqual(result["verdict"], "STABLE")
        item = next(i for i in result["items"] if i["item"] == "rigour median")
        self.assertEqual((item["control"], item["moved"]), ("2.5 (-0.5)", False))

    def test_presentation_change_moves_repeat_not_rewrite(self):
        control = consolidated(scores=with_median("presentation", 4))
        self.assertEqual(self.stability(control, "repeat")["verdict"], "MOVED")
        rewrite = self.stability(control, "rewrite")
        self.assertEqual(rewrite["verdict"], "STABLE")
        item = next(i for i in rewrite["items"] if i["item"] == "presentation median")
        self.assertEqual((item["control"], item["moved"]), ("4 (+1)", False))

    def test_critical_count_change_moves(self):
        clusters = [{"severity": "critical", "late": False}, {"severity": "major", "late": False}]
        result = self.stability(consolidated(clusters=clusters))
        self.assertEqual(result["reasons"], ["critical clusters (counted): 0 -> 1"])

    def test_major_count_change_is_stable(self):
        clusters = [{"severity": "major", "late": False}] * 3
        self.assertEqual(self.stability(consolidated(clusters=clusters))["verdict"], "STABLE")

    def test_late_major_cluster_not_counted(self):
        late_major = [{"severity": "major", "late": False}, {"severity": "major", "late": True}]
        result = self.stability(consolidated(clusters=late_major))
        item = next(i for i in result["items"] if i["item"] == "major clusters (counted)")
        self.assertEqual((item["baseline"], item["control"]), ("1", "1"))
        late_critical = late_major[:1] + [{"severity": "critical", "late": True}]
        self.assertEqual(self.stability(consolidated(clusters=late_critical))["verdict"], "MOVED")

    def test_repeat_with_different_sha_is_usage_error(self):
        paths = self.workspaces(consolidated(), consolidated(), SHA["rewrite"])
        self.assert_usage_error(run(COMPARE, *paths, "--kind", "repeat"),
                                "--kind repeat expects the same frozen manuscripts")

    def test_rewrite_with_equal_sha_is_usage_error(self):
        paths = self.workspaces(consolidated(), consolidated(), SHA["repeat"])
        self.assert_usage_error(run(COMPARE, *paths, "--kind", "rewrite"),
                                "--kind rewrite expects different frozen manuscripts")

    def test_partial_panel_is_usage_error(self):
        partial = consolidated(roles_run=["methods"])
        r = self.compare(consolidated(), partial)
        self.assert_usage_error(r, "not a full panel review")
        self.assertIn("lacks editor, domain, presentation, devils-advocate", r.stderr)

    def test_missing_findings_final_is_usage_error(self):
        baseline, control = self.workspaces(consolidated(), consolidated(), SHA["repeat"])
        os.remove(os.path.join(control, "findings_final.json"))
        self.assert_usage_error(run(COMPARE, baseline, control, "--kind", "repeat"),
                                "run consolidate_review.py on it first")

    def test_unreadable_or_shaless_meta_is_usage_error(self):
        baseline, control = self.workspaces(consolidated(), consolidated(), SHA["repeat"])
        meta = os.path.join(control, "meta.json")
        with open(meta, "w", encoding="utf-8") as f:
            json.dump({"source": "manuscript.md"}, f)
        self.assert_usage_error(run(COMPARE, baseline, control, "--kind", "repeat"),
                                f"{meta}: no readable sha256 of the frozen manuscript (no sha256")
        os.remove(meta)
        self.assert_usage_error(run(COMPARE, baseline, control, "--kind", "repeat"),
                                f"{meta}: no readable sha256 of the frozen manuscript")

    def test_final_lacking_a_read_field_is_usage_error(self):
        complete = consolidated()
        lacking = {"decision": without(complete, "decision"),
                   "desk_decision.verdict": consolidated(desk_decision=None),
                   "clusters": without(complete, "clusters"),
                   "scores.significance.median": consolidated(scores=without(
                       complete["scores"], "significance"))}
        for field, control in lacking.items():
            r = self.compare(complete, control)
            self.assert_usage_error(r, f"findings_final.json has no usable {field};")
            self.assertIn(os.path.join(self.dir, "control"), r.stderr)

    def test_unwritable_report_is_usage_error_and_removes_written_json(self):
        out_json = os.path.join(self.dir, "stability.json")
        r = self.compare(consolidated(), consolidated(), "--json", out_json,
                         "--out", os.path.join(self.dir, "absent", "stability.md"))
        self.assert_usage_error(r, "compare_panels: cannot write")
        self.assertFalse(os.path.exists(out_json))
        self.assertEqual(r.stdout, "")

    def test_missing_or_unknown_kind_is_usage_error(self):
        paths = self.workspaces(consolidated(), consolidated(), SHA["repeat"])
        for kind_args in ([], ["--kind", "twice"]):
            self.assert_usage_error(run(COMPARE, *paths, *kind_args),
                                    "--kind must be repeat or rewrite")

    def test_json_shape(self):
        result = self.stability(consolidated(ready=False), "rewrite")
        self.assertEqual(set(result), {"kind", "verdict", "reasons", "items"})
        self.assertEqual(result["kind"], "rewrite")
        self.assertEqual(len(result["items"]), 3 + len(DIMENSIONS) + 3)
        self.assertEqual(result["items"][1],
                         {"item": "readiness", "baseline": "READY", "control": "NOT READY",
                          "moved": True})

    def test_out_writes_report_and_prints_one_line(self):
        out = os.path.join(self.dir, "stability.md")
        r = self.compare(consolidated(), consolidated(ready=False), "--out", out)
        with open(out, encoding="utf-8") as f:
            report = f.read()
        self.assertEqual(r.stdout.strip(), f"panel stability (repeat): MOVED; report: {out}")
        self.assertTrue(report.startswith("# Panel stability (repeat): MOVED"))
        self.assertIn("| readiness | READY | NOT READY | yes |", report)
        self.assertIn("## How to read this", report)


if __name__ == "__main__":
    unittest.main()
