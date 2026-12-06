"""Tests for manuscript-review scripts and the manuscript checker. Standard library only.

    python -m unittest discover tests
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, "plugins", "academic-writing", "skills")
REVIEW = os.path.join(SKILLS, "manuscript-review", "scripts")
CHECK = os.path.join(SKILLS, "manuscript-proofreading", "scripts", "check_manuscript_en.py")
sys.path.insert(0, REVIEW)
import claim_strength  # noqa: E402
import diff_review  # noqa: E402
import issue_matching  # noqa: E402

MANUSCRIPT = """# Label definitions decide whether evaluation conclusions transfer

## Abstract

We test whether model rankings transfer between regions. Rankings agree in 81% of resamples
under a per-unit target and disagree under a pooled target.

## 1. Introduction

Models are usually evaluated in one region (Smith et al. 2020). Whether rankings transfer is
rarely tested.

## 2. Results

Rankings agree in 81% of resamples under a per-unit target (Table 1).

**Table 1.** Agreement by target.

## 3. Discussion

A pooled target builds regional base rates into the label.

## References

Smith J, Doe A (2020) A study of evaluation. J Test 1:1-2
"""


def run(script, *args):
    return subprocess.run([sys.executable, script, *args], capture_output=True, text=True,
                          encoding="utf-8")


def finding(title, quote, **fields):
    return {"title": title, "severity": "major", "dimension": "argument", "line": 1, "quote": quote,
            "problem": title + " matters.", "fix": "Do something specific.", **fields}


def role_file(ws, role, findings, score=3):
    data = {"role": role, "scores": {d: score for d in (
        "originality", "rigour", "evidence", "argument", "presentation", "literature", "significance")},
        "findings": findings}
    with open(os.path.join(ws, "findings", role + ".json"), "w", encoding="utf-8") as f:
        json.dump(data, f)


RETITLED = MANUSCRIPT.replace("# Label definitions decide whether evaluation conclusions transfer",
                              "# Evaluation conclusions depend on how labels are defined")


class ReviewFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ms = os.path.join(self.tmp, "paper.md")
        with open(self.ms, "w", encoding="utf-8") as f:
            f.write(MANUSCRIPT)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def prepare(self, name, src=None):
        ws = os.path.join(self.tmp, name)
        r = run(os.path.join(REVIEW, "prepare_review.py"), src or self.ms, "--out", ws)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return ws

    def consolidate(self, ws):
        r = run(os.path.join(REVIEW, "consolidate_review.py"), ws)
        with open(os.path.join(ws, "findings_final.json"), encoding="utf-8") as f:
            return r, json.load(f)

    def test_prepare_creates_workspace(self):
        ws = self.prepare("r1")
        for name in ("manuscript.md", "manuscript_numbered.md", "sections.json", "machine.json",
                     "meta.json", "PANEL.md"):
            self.assertTrue(os.path.exists(os.path.join(ws, name)), name)
        with open(os.path.join(ws, "manuscript_numbered.md"), encoding="utf-8") as f:
            self.assertTrue(f.readline().startswith("L0001| # Label"))
        self.assertEqual(run(os.path.join(REVIEW, "prepare_review.py"), self.ms, "--out", ws).returncode, 2)

    def test_quote_verification_and_line_correction(self):
        ws = self.prepare("r1")
        role_file(ws, "methods", [
            finding("Gap asserted", "Whether rankings transfer is\nrarely tested.", line=40),
            finding("Invented", "this sentence is not in the manuscript anywhere"),
        ])
        r, out = self.consolidate(ws)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(len(out["clusters"]), 1)
        self.assertEqual(out["clusters"][0]["line"], 10)  # wrapped quote found where it starts
        self.assertEqual(len(out["set_aside"]), 1)

    def test_consensus_and_decision(self):
        ws = self.prepare("r1")
        q = "Rankings agree in 81% of resamples under a per-unit target"
        role_file(ws, "editor", [finding("Scope overstated", q, severity="critical", line=16)])
        role_file(ws, "devils-advocate", [finding("Overgeneralised scope", q, severity="major", line=16)])
        _, out = self.consolidate(ws)
        top = out["clusters"][0]
        self.assertEqual(top["consensus"], 2)
        self.assertEqual(top["severity"], "critical")
        self.assertEqual(out["decision"], "Reject in current form")

    def test_schema_errors_reported(self):
        ws = self.prepare("r1")
        with open(os.path.join(ws, "findings", "domain.json"), "w", encoding="utf-8") as f:
            json.dump({"role": "domain", "scores": {"rigour": 9}, "findings": [{"title": "x"}]}, f)
        r, _ = self.consolidate(ws)
        self.assertEqual(r.returncode, 1)
        with open(os.path.join(ws, "report.md"), encoding="utf-8") as f:
            self.assertIn("Schema errors", f.read())

    def test_diff_resolved_open_and_not_rechecked(self):
        ws1 = self.prepare("r1")
        role_file(ws1, "editor", [finding("Title too narrow", "Label definitions decide whether evaluation", line=1)])
        role_file(ws1, "methods", [finding("Gap asserted", "Whether rankings transfer is", severity="minor", line=11)])
        role_file(ws1, "domain", [finding("Pooled target claim unsupported",
                                          "A pooled target builds regional base rates into the label.", line=22)])
        self.consolidate(ws1)
        ws2 = self.prepare("r2", Impact.revise(self, RETITLED))
        role_file(ws2, "editor", [])  # editor ran again and no longer raises the title
        role_file(ws2, "domain", [finding("Pooled target claim still unsupported",
                                          "A pooled target builds regional base rates into the label.", line=22)])
        self.consolidate(ws2)
        r = run(os.path.join(REVIEW, "diff_review.py"), ws1, ws2)
        self.assertEqual(r.returncode, 1)  # a major issue is still open
        with open(os.path.join(ws2, "diff.md"), encoding="utf-8") as f:
            diff = f.read()
        self.assertIn("## Resolved (1)", diff)
        self.assertIn("## Still open (1)", diff)
        self.assertIn("## Not re-checked (1)", diff)  # methods did not run again

    def test_diff_matches_quotes_regardless_of_case_and_marks(self):
        earlier = {"title": "Alpha", "dimension": "argument",
                   "quote": "The **Pooled Target** builds  base rates"}
        later = {"title": "Beta", "dimension": "rigour",
                 "quote": "the pooled target builds base rates into the label"}
        self.assertTrue(diff_review.sama(earlier, later))


class Readiness(unittest.TestCase):
    """Submission readiness is judged apart from the decision (decision-rules.md)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ms = os.path.join(self.tmp, "paper.md")
        with open(self.ms, "w", encoding="utf-8") as f:
            f.write(MANUSCRIPT)
        self.fit = os.path.join(self.tmp, "Target_Journals.md")
        with open(self.fit, "w", encoding="utf-8") as f:
            f.write("# Fit\n\nAims: evaluation of ML models.\nRecent: A 2025; B 2026; C 2026.\n")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def prepare(self, name, fit=True, src=None):
        ws = os.path.join(self.tmp, name)
        args = [src or self.ms, "--out", ws] + (["--fit", self.fit] if fit else [])
        r = run(os.path.join(REVIEW, "prepare_review.py"), *args)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return ws

    def editor(self, ws, verdict="send_to_review", significance=3, findings=()):
        role_file(ws, "editor", list(findings))
        path = os.path.join(ws, "findings", "editor.json")
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        data["scores"]["significance"] = significance
        if verdict:
            data["desk_decision"] = {"verdict": verdict, "reason": "Readers of the journal would use it."}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def consolidate(self, ws, *extra):
        r = run(os.path.join(REVIEW, "consolidate_review.py"), ws, *extra)
        with open(os.path.join(ws, "findings_final.json"), encoding="utf-8") as f:
            return r, json.load(f)

    def failed(self, out):
        return {x["condition"] for x in out["readiness"] if not x["passed"]}

    def test_fit_file_copied_and_recorded(self):
        ws = self.prepare("r1")
        self.assertTrue(os.path.exists(os.path.join(ws, "journal_fit.md")))
        with open(os.path.join(ws, "meta.json"), encoding="utf-8") as f:
            self.assertTrue(json.load(f)["journal_fit"])
        missing = run(os.path.join(REVIEW, "prepare_review.py"), self.ms, "--out",
                      os.path.join(self.tmp, "r2"), "--fit", os.path.join(self.tmp, "nope.md"))
        self.assertEqual(missing.returncode, 2)

    def others(self, ws, roles=("methods", "domain", "presentation", "devils-advocate")):
        for r in roles:
            role_file(ws, r, [])

    def test_ready_when_every_condition_holds(self):
        ws = self.prepare("r1")
        self.editor(ws)
        self.others(ws)
        r, out = self.consolidate(ws)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertTrue(out["ready"], out["readiness"])
        with open(os.path.join(ws, "report.md"), encoding="utf-8") as f:
            report = f.read()
        self.assertLess(report.index("Submission readiness: READY"), report.index("## Decision"))

    def test_major_revision_can_still_be_not_ready(self):
        ws = self.prepare("r1")
        q = "Rankings agree in 81% of resamples under a per-unit target"
        self.editor(ws, verdict="desk_reject", significance=2, findings=[finding("Local result", q, line=16)])
        _, out = self.consolidate(ws)
        self.assertEqual(out["decision"], "Minor revision")
        self.assertFalse(out["ready"])
        self.assertIn("Editor would send it to reviewers", self.failed(out))
        self.assertIn("Median significance >= 3", self.failed(out))

    def test_no_fit_evidence_is_not_ready(self):
        ws = self.prepare("r1", fit=False)
        self.editor(ws)
        self.others(ws)
        _, out = self.consolidate(ws)
        self.assertFalse(out["ready"])
        self.assertEqual(self.failed(out), {"Fit evidence for the target journal (journal_fit.md)"})

    def test_partial_recheck_is_not_ready(self):
        ws = self.prepare("r1")
        self.editor(ws)
        self.others(ws, roles=("devils-advocate",))
        _, out = self.consolidate(ws)
        self.assertFalse(out["ready"])
        self.assertEqual(self.failed(out), {"Full panel ran (all five roles)"})

    def test_missing_desk_decision_is_schema_error_and_not_ready(self):
        ws = self.prepare("r1")
        self.editor(ws, verdict=None)
        r, out = self.consolidate(ws)
        self.assertEqual(r.returncode, 1)
        self.assertFalse(out["ready"])

    def test_broken_role_file_is_not_ready(self):
        ws = self.prepare("r1")
        self.editor(ws)
        self.others(ws)
        with open(os.path.join(ws, "findings", "methods.json"), "w", encoding="utf-8") as f:
            f.write('{"role": "methods", "scores": {')
        r, out = self.consolidate(ws)
        self.assertEqual(r.returncode, 1)
        self.assertFalse(out["ready"])
        self.assertEqual(self.failed(out), {"No schema errors (every output file usable)"})

    def test_diff_flags_resolved_issues_without_significance_gain(self):
        ws1 = self.prepare("r1")
        self.editor(ws1, findings=[finding("Title too narrow", "Label definitions decide whether evaluation")])
        self.others(ws1)
        self.consolidate(ws1)
        ws2 = self.prepare("r2", src=Impact.revise(self, RETITLED))
        self.editor(ws2)
        self.others(ws2)
        self.consolidate(ws2)
        run(os.path.join(REVIEW, "diff_review.py"), ws1, ws2)
        with open(os.path.join(ws2, "diff.md"), encoding="utf-8") as f:
            diff = f.read()
        self.assertIn("Submission readiness: **READY** -> **READY**", diff)
        self.assertIn("median significance did not rise", diff)


class Checker(unittest.TestCase):
    def test_json_output(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "paper.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write(MANUSCRIPT.replace("agree in 81% of resamples\nunder", "agree in 82% of resamples\nunder"))
            r = run(CHECK, "--json", "--heavy", p)
            data = json.loads(r.stdout)
            self.assertTrue(any("82%" in x["message"] for x in data))
            self.assertEqual(r.returncode, 1)


COMBINED_SECTIONS = """# Title

## 1. Introduction

Intro.

## 3. Results and Discussion

Overview AUC 0.811.

### 3.1 Accuracy

The AUC was 0.823.

### 3.2 Discussion

The AUC of 0.823 holds, and 0.777 is new.

## 4. Conclusions

Recall 0.655 appears only here.
"""


class CombinedResultsAndDiscussion(unittest.TestCase):
    def test_results_subsections_are_not_discussion(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "paper.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write(COMBINED_SECTIONS)
            r = run(CHECK, "--json", p)
            new = [x["message"] for x in json.loads(r.stdout) if "does not appear earlier" in x["message"]]
            self.assertEqual(sorted(new), sorted(MSG_NEW.format(n) for n in ("0.777", "0.655")))


MSG_NEW = "number '{}' in Discussion/Conclusion does not appear earlier: new result in the Discussion?"


class GenreMoves(unittest.TestCase):
    def light(self, extra):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "paper.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write(MANUSCRIPT.replace("A pooled target builds", extra + "\n\nA pooled target builds"))
            r = run(CHECK, "--json", p)
            return [x["message"] for x in json.loads(r.stdout) if x["weight"] == "light"]

    def test_flags_asserted_gap_accusation_and_untested_significance(self):
        msgs = self.light("To the best of our knowledge, no study has done this. "
                          "Smith et al. (2020) incorrectly split the records. The gain was significant.")
        self.assertTrue(any("gap asserted" in m for m in msgs))
        self.assertTrue(any("names authors" in m for m in msgs))
        self.assertTrue(any("'significant(ly)'" in m for m in msgs))

    def test_cited_gap_tested_significance_and_clinical_usage_pass(self):
        msgs = self.light("No prior studies have tested this (Smith et al., 2020). "
                          "The gain was significant (p < 0.01). Volunteers had no significant arrhythmia.")
        self.assertFalse(any("gap asserted" in m or "'significant(ly)'" in m for m in msgs))


class CitedTables(unittest.TestCase):
    def test_table_of_cited_paper_is_not_a_missing_table(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "paper.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write(MANUSCRIPT.replace("A pooled target builds",
                                           "As in Table 7 of Smith et al. (2020), a pooled target builds"))
            r = run(CHECK, "--json", "--heavy", p)
            self.assertFalse(any("Table 7" in x["message"] for x in json.loads(r.stdout)))


class Merges(unittest.TestCase):
    setUp, tearDown = ReviewFlow.setUp, ReviewFlow.tearDown
    prepare, consolidate = ReviewFlow.prepare, ReviewFlow.consolidate

    def test_merge_map_joins_distant_findings(self):
        ws = self.prepare("r1")
        role_file(ws, "editor", [dict(finding("Title overclaims", "Label definitions decide whether evaluation", line=1), id="E1")])
        role_file(ws, "methods", [dict(finding("Discussion overclaims", "A pooled target builds regional base rates into the label.", line=22), id="M1")])
        with open(os.path.join(ws, "merges.json"), "w", encoding="utf-8") as f:
            json.dump([["editor:E1", "methods:M1"], ["methods:NOPE"]], f)
        r, out = self.consolidate(ws)
        self.assertEqual(len(out["clusters"]), 1)
        self.assertEqual(out["clusters"][0]["consensus"], 2)
        self.assertEqual(r.returncode, 1)  # unknown id in merges.json is reported


class NotAssessable(unittest.TestCase):
    setUp, tearDown = ReviewFlow.setUp, ReviewFlow.tearDown
    prepare, consolidate = ReviewFlow.prepare, ReviewFlow.consolidate

    def test_listed_in_report_and_malformed_entry_rejected(self):
        ws = self.prepare("r1")
        role_file(ws, "methods", [])
        with open(os.path.join(ws, "findings", "methods.json"), encoding="utf-8") as f:
            data = json.load(f)
        data["not_assessable"] = [{"question": "Is the split by region?", "missing": "split procedure"},
                                  {"question": "no missing field"}]
        with open(os.path.join(ws, "findings", "methods.json"), "w", encoding="utf-8") as f:
            json.dump(data, f)
        r, out = self.consolidate(ws)
        self.assertEqual(r.returncode, 1)  # the malformed entry is a schema error
        self.assertEqual(len(out["not_assessable"]), 1)
        with open(os.path.join(ws, "report.md"), encoding="utf-8") as f:
            self.assertIn("Is the split by region? — missing: split procedure", f.read())


class Impact(unittest.TestCase):
    setUp, tearDown = ReviewFlow.setUp, ReviewFlow.tearDown
    prepare = ReviewFlow.prepare
    IMPACT = os.path.join(REVIEW, "impact_review.py")

    def revise(self, text):
        p = os.path.join(self.tmp, "paper_v2.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p

    def test_value_changed_in_results_but_not_in_abstract(self):
        ws1 = self.prepare("r1")
        v2 = self.revise(MANUSCRIPT.replace("Rankings agree in 81% of resamples under a per-unit target (Table 1).",
                                            "Rankings agree in 78% of resamples under a per-unit target (Table 1)."))
        ws2 = self.prepare("r2", v2)
        r = run(self.IMPACT, ws1, ws2)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        with open(os.path.join(ws2, "impact.md"), encoding="utf-8") as f:
            rep = f.read()
        self.assertIn("`81%` (2 -> 1): L5 (Abstract)", rep)
        self.assertIn("| 2. Results | 1 |", rep)
        self.assertIn("Not edited: ", rep)

    def test_deleted_sentence_is_not_a_stale_value(self):
        v2 = self.revise(MANUSCRIPT.replace("Rankings agree in 81% of resamples under a per-unit target (Table 1).\n", ""))
        r = run(self.IMPACT, self.ms, v2)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("(0)", r.stdout)

    def test_declared_change_and_reference_numbers_ignored(self):
        v2 = self.revise(MANUSCRIPT.replace("J Test 1:1-2", "J Test 12:10-20"))
        r = run(self.IMPACT, self.ms, v2, "--change", "per-unit=per-region")
        self.assertEqual(r.returncode, 1)
        self.assertIn("OLD still at L6 (Abstract), L15 (2. Results)", r.stdout)
        self.assertNotIn("`12`", r.stdout.split("## Changed")[1].split("## Sections")[0])


DISCUSSION = "A pooled target builds regional base rates into the label."
REVISED_DISCUSSION = "A pooled target builds regional base rates into every label."
INTRO_QUOTE = "Whether rankings transfer is"


class LateFindings(unittest.TestCase):
    """Re-review guard: issues on text the previous full panel already read (late_findings.py)."""

    setUp, tearDown = Readiness.setUp, Readiness.tearDown
    prepare, editor, others = Readiness.prepare, Readiness.editor, Readiness.others
    consolidate, revise = Readiness.consolidate, Impact.revise

    def full_panel(self, name, findings=None, src=None):
        findings = findings or {}
        ws = self.prepare(name, src=src)
        self.editor(ws, findings=findings.get("editor", ()))
        for role in ("methods", "domain", "presentation", "devils-advocate"):
            role_file(ws, role, findings.get(role, []))
        return ws

    def rereview(self, findings, src=None, earlier=None):
        ws1 = self.full_panel("r1", earlier)
        self.consolidate(ws1)
        ws2 = self.full_panel("r2", findings, src)
        r, out = self.consolidate(ws2, "--previous", ws1)
        return ws1, ws2, r, out

    def report(self, ws):
        with open(os.path.join(ws, "report.md"), encoding="utf-8") as f:
            return f.read()

    def revised_manuscript(self):
        return self.revise(MANUSCRIPT.replace(DISCUSSION, REVISED_DISCUSSION))

    def test_late_major_on_unchanged_text_is_listed_apart_and_not_counted(self):
        late = finding("Pooled target unexplained", DISCUSSION)
        ws1, ws2, r, out = self.rereview({"methods": [late]})
        self.assertEqual(out["decision"], "Accept with polishing")
        self.assertTrue(out["clusters"][0]["late"])
        self.assertEqual(out["late"], ["methods:methods-1"])
        self.assertEqual(out["previous"], os.path.abspath(ws1))
        self.assertIn(", 1 late (not counted)", r.stdout)
        report = self.report(ws2)
        self.assertIn("## Raised late: text the previous full panel already read (1)", report)
        self.assertNotIn("## Issues raised by one role", report)
        self.assertNotIn("Pooled target unexplained", report.split("## Revision roadmap")[1])

    def test_late_critical_still_counts(self):
        late = finding("Pooled target unexplained", DISCUSSION, severity="critical")
        _, ws2, _, out = self.rereview({"methods": [late]})
        self.assertEqual(out["decision"], "Major revision")
        self.assertTrue(out["clusters"][0]["late"])
        report = self.report(ws2)
        self.assertIn("Pooled target unexplained (late — counts because critical)", report)
        self.assertNotIn("## Raised late", report)

    def test_finding_on_revised_text_is_not_late(self):
        fresh = finding("Pooled target unexplained", REVISED_DISCUSSION)
        _, _, _, out = self.rereview({"methods": [fresh]}, src=self.revised_manuscript())
        self.assertEqual(out["late"], [])
        self.assertFalse(out["clusters"][0]["late"])
        self.assertEqual(out["decision"], "Minor revision")

    def test_finding_matching_earlier_cluster_is_not_late(self):
        earlier = {"domain": [finding("Pooled target claim unsupported", DISCUSSION)]}
        again = finding("Pooled target claim still unsupported", DISCUSSION)
        _, _, _, out = self.rereview({"domain": [again]}, earlier=earlier)
        self.assertEqual(out["late"], [])
        self.assertEqual(out["decision"], "Minor revision")

    def test_partial_previous_panel_makes_nothing_late(self):
        ws1 = self.prepare("r1")
        self.editor(ws1)
        self.others(ws1, roles=("methods",))
        self.consolidate(ws1)
        ws2 = self.full_panel("r2", {"methods": [finding("Pooled target unexplained", DISCUSSION)]})
        _, out = self.consolidate(ws2, "--previous", ws1)
        self.assertEqual(out["late"], [])
        self.assertEqual(out["decision"], "Minor revision")

    def test_unreadable_previous_workspace_is_schema_error_and_guard_off(self):
        ws2 = self.full_panel("r2", {"methods": [finding("Pooled target unexplained", DISCUSSION)]})
        missing = os.path.join(self.tmp, "no-such-workspace")
        r, out = self.consolidate(ws2, "--previous", missing)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIsNone(out["previous"])
        self.assertEqual(out["decision"], "Minor revision")
        schema_errors = self.report(ws2).split("## Schema errors")[1]
        self.assertIn(f"previous workspace {missing}: not readable", schema_errors)
        self.assertIn("late-finding guard not applied", schema_errors)

    def test_impact_hands_previous_workspace_to_consolidate(self):
        ws1 = self.full_panel("r1", {"methods": [finding("Gap asserted without citation", INTRO_QUOTE)]})
        self.consolidate(ws1)
        ws2 = self.full_panel("r2", {"domain": [finding("Pooled target unexplained", DISCUSSION)]})
        r = run(Impact.IMPACT, ws1, ws2)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(ws2, "previous.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"workspace": os.path.abspath(ws1)})
        with open(os.path.join(ws2, "impact.md"), encoding="utf-8") as f:
            impact = f.read()
        self.assertIn("## Earlier issues to re-check first (1)", impact)
        self.assertIn("- [major] Gap asserted without citation (roles: methods)", impact)
        _, out = self.consolidate(ws2)
        self.assertEqual(out["previous"], os.path.abspath(ws1))
        self.assertEqual(out["late"], ["domain:domain-1"])

    def test_diff_separates_late_new_issues(self):
        findings = {"methods": [finding("Gap asserted without citation", INTRO_QUOTE)],
                    "domain": [finding("Pooled target unexplained", REVISED_DISCUSSION, line=21)]}
        ws1, ws2, _, _ = self.rereview(findings, src=self.revised_manuscript())
        r = run(os.path.join(REVIEW, "diff_review.py"), ws1, ws2)
        with open(os.path.join(ws2, "diff.md"), encoding="utf-8") as f:
            diff = f.read()
        self.assertIn("## New on revised text (1)", diff)
        self.assertIn("## Raised late on unchanged text (1): not counted unless critical", diff)
        self.assertIn("2 new (1 raised late)", r.stdout)


class ConcessionGuard(unittest.TestCase):
    """An earlier issue whose quoted passage is unchanged is dropped, not resolved."""

    setUp, tearDown = Readiness.setUp, Readiness.tearDown
    prepare, editor, consolidate = Readiness.prepare, Readiness.editor, Readiness.consolidate
    revise, full_panel = Impact.revise, LateFindings.full_panel

    def rereview(self, src=None):
        ws1 = self.full_panel("r1", {"domain": [finding("Pooled target claim unsupported", DISCUSSION)]})
        self.consolidate(ws1)
        ws2 = self.full_panel("r2", src=src)
        self.consolidate(ws2)
        return ws2, run(os.path.join(REVIEW, "diff_review.py"), ws1, ws2)

    def diff(self, ws):
        with open(os.path.join(ws, "diff.md"), encoding="utf-8") as f:
            return f.read()

    def test_unchanged_quote_is_dropped_without_text_change_not_resolved(self):
        ws2, r = self.rereview()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)  # a report for the author, not a gate
        diff = self.diff(ws2)
        self.assertIn("## Resolved (0)", diff)
        dropped = diff.split("## Dropped without a text change (1)")[1].split("## Still open")[0]
        self.assertIn("The passage these issues quote is unchanged in the revision", dropped)
        self.assertIn("- [major] Pooled target claim unsupported (roles: domain)", dropped)
        self.assertIn("0 resolved", r.stdout)
        self.assertIn("dropped without a text change: 1", r.stdout)

    def test_changed_quote_is_resolved(self):
        ws2, r = self.rereview(src=self.revise(MANUSCRIPT.replace(DISCUSSION, REVISED_DISCUSSION)))
        diff = self.diff(ws2)
        self.assertIn("## Resolved (1)", diff)
        self.assertIn("## Dropped without a text change (0)", diff)
        self.assertNotIn("The passage these issues quote", diff)
        self.assertIn("dropped without a text change: 0", r.stdout)

    def test_serious_dropped_issues_listed_first(self):
        minor = {"severity": "minor", "title": "Wording", "roles": ["presentation"]}
        critical = {"severity": "critical", "title": "Leakage", "roles": ["methods"]}
        major = {"severity": "major", "title": "Scope", "roles": ["editor"]}
        lines = diff_review.bagian_tanpa_ubahan([minor, major, critical])
        items = [line for line in lines if line.startswith("- ")]
        self.assertEqual(items, ["- [critical] Leakage (roles: methods)", "- [major] Scope (roles: editor)",
                                 "- [minor] Wording (roles: presentation)"])

    def test_missing_frozen_copy_skips_guard_with_note(self):
        self.assert_guard_skipped(os.remove)

    def test_undecodable_frozen_copy_skips_guard_with_note(self):
        def undecodable(frozen):
            with open(frozen, "wb") as f:
                f.write(b"\xff\xfe\x00 not utf-8 \xe9")
        self.assert_guard_skipped(undecodable)

    def assert_guard_skipped(self, spoil):
        ws1 = self.full_panel("r1", {"domain": [finding("Pooled target claim unsupported", DISCUSSION)]})
        self.consolidate(ws1)
        ws2 = self.full_panel("r2")
        self.consolidate(ws2)
        spoil(os.path.join(ws2, "manuscript.md"))
        r = run(os.path.join(REVIEW, "diff_review.py"), ws1, ws2)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("dropped-without-a-text-change check skipped", r.stdout.splitlines()[0])
        diff = self.diff(ws2)
        self.assertIn("## Resolved (1)", diff)
        self.assertIn("## Dropped without a text change (0)", diff)

    def test_matching_without_revised_lines_keeps_old_behaviour(self):
        earlier = {"clusters": [{"title": "Pooled target claim unsupported", "severity": "major",
                                 "dimension": "argument", "roles": ["domain"], "quote": DISCUSSION}]}
        later = {"clusters": [], "roles_run": ["domain"]}
        old = issue_matching.cocokkan(earlier, later)
        self.assertEqual((len(old.selesai), old.tanpa_ubahan), (1, []))
        guarded = issue_matching.cocokkan(earlier, later, MANUSCRIPT.splitlines())
        self.assertEqual((guarded.selesai, len(guarded.tanpa_ubahan)), ([], 1))


class FailurePaths(unittest.TestCase):
    """An unreadable input ends as a schema error or a one-line usage error, never a traceback."""

    setUp, tearDown = Readiness.setUp, Readiness.tearDown
    prepare, editor, consolidate = Readiness.prepare, Readiness.editor, Readiness.consolidate
    full_panel, report = LateFindings.full_panel, LateFindings.report
    CONSOLIDATE = os.path.join(REVIEW, "consolidate_review.py")

    def assert_usage_error(self, r, *expected):
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1, r.stderr)
        for text in expected:
            self.assertIn(text, r.stderr)

    def schema_errors(self, ws):
        return self.report(ws).split("## Schema errors")[1]

    def test_unreadable_role_file_is_schema_error(self):
        ws = self.full_panel("r1")
        with open(os.path.join(ws, "findings", "methods.json"), "wb") as f:
            f.write(b'{"role": "methods\xff"}')
        os.remove(os.path.join(ws, "findings", "domain.json"))
        os.mkdir(os.path.join(ws, "findings", "domain.json"))
        r, _ = self.consolidate(ws)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("methods: not readable", self.schema_errors(ws))
        self.assertIn("domain: not readable", self.schema_errors(ws))

    def test_workspace_not_prepared_is_usage_error(self):
        empty = os.path.join(self.tmp, "empty")
        os.mkdir(empty)
        self.assert_usage_error(run(self.CONSOLIDATE, empty),
                                f"{empty} is not a workspace prepared by prepare_review.py")
        sections = self.full_panel("no-sections")
        os.remove(os.path.join(sections, "sections.json"))
        self.assert_usage_error(run(self.CONSOLIDATE, sections), "sections.json")
        findings = self.full_panel("no-findings")
        shutil.rmtree(os.path.join(findings, "findings"))
        self.assert_usage_error(run(self.CONSOLIDATE, findings), "no findings/ folder")

    def test_invalid_optional_file_is_schema_error(self):
        ws = self.full_panel("r1")
        with open(os.path.join(ws, "machine.json"), "w", encoding="utf-8") as f:
            f.write("[{")
        r, _ = self.consolidate(ws)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("machine.json: not readable as JSON", self.schema_errors(ws))

    def test_invalid_previous_json_turns_guard_off(self):
        ws = self.full_panel("r2", {"methods": [finding("Pooled target unexplained", DISCUSSION)]})
        previous = os.path.join(ws, "previous.json")
        with open(previous, "w", encoding="utf-8") as f:
            json.dump({"folder": "elsewhere"}, f)
        r, out = self.consolidate(ws)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIsNone(out["previous"])
        self.assertEqual(out["late"], [])
        self.assertIn(f"previous workspace {previous}: not readable", self.schema_errors(ws))

    def test_impact_reports_unwritable_previous_json(self):
        ws1, ws2 = self.prepare("r1"), self.prepare("r2")
        os.mkdir(os.path.join(ws2, "previous.json"))
        self.assert_usage_error(run(Impact.IMPACT, ws1, ws2), "previous.json")

    def test_impact_reports_invalid_earlier_findings_and_missing_input(self):
        ws1, ws2 = self.prepare("r1"), self.prepare("r2")
        with open(os.path.join(ws1, "findings_final.json"), "w", encoding="utf-8") as f:
            f.write("{")
        self.assert_usage_error(run(Impact.IMPACT, ws1, ws2),
                                f"previous workspace {ws1}: not readable", "consolidate_review.py")
        self.assertFalse(os.path.exists(os.path.join(ws2, "previous.json")))
        missing = os.path.join(self.tmp, "nope.md")
        self.assert_usage_error(run(Impact.IMPACT, missing, self.ms), "nope.md")

    def test_diff_needs_consolidated_workspaces(self):
        ws1 = self.full_panel("r1")
        self.consolidate(ws1)
        ws2 = self.prepare("r2")
        self.assert_usage_error(run(os.path.join(REVIEW, "diff_review.py"), ws1, ws2),
                                f"{ws2}: no readable findings_final.json",
                                "run consolidate_review.py on it first")

    def test_diff_rejects_findings_final_that_is_not_an_object(self):
        ws1 = self.full_panel("r1")
        self.consolidate(ws1)
        ws2 = self.full_panel("r2")
        self.consolidate(ws2)
        with open(os.path.join(ws2, "findings_final.json"), "w", encoding="utf-8") as f:
            f.write("[]")
        self.assert_usage_error(run(os.path.join(REVIEW, "diff_review.py"), ws1, ws2),
                                f"{ws2}: no readable findings_final.json")


class ClaimStrength(unittest.TestCase):
    """Sentences whose claim got stronger between versions (claim_strength.py)."""

    OLD = ["# Results", "", "Our results were comparable to the baseline on every site.", "",
           "The model may reduce errors on rare classes. The baseline clearly fails on long records."]

    def test_comparable_to_as_good_as_is_flagged(self):
        new = [line.replace("were comparable to", "were as good as") for line in self.OLD]
        pairs = claim_strength.menguat(self.OLD, new)
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["line"], 3)
        self.assertEqual((pairs[0]["dropped"], pairs[0]["added"]), (["comparable"], ["as good as"]))

    def test_reworded_sentence_of_same_strength_is_not_flagged(self):
        new = [line.replace("may reduce", "might lower") for line in self.OLD]
        self.assertEqual(claim_strength.menguat(self.OLD, new), [])

    def test_moved_unchanged_sentence_is_not_flagged(self):
        new = self.OLD[:4] + ["The baseline clearly fails on long records. "
                              "The model may reduce errors on rare classes."]
        self.assertEqual(claim_strength.menguat(self.OLD, new), [])

    def test_impact_lists_stronger_claim_and_exits_1(self):
        with tempfile.TemporaryDirectory() as d:
            paths = [os.path.join(d, name) for name in ("old.md", "new.md")]
            for path, verb in zip(paths, ("were comparable to", "were as good as")):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(MANUSCRIPT.replace(
                        DISCUSSION, f"{DISCUSSION} Pooled rankings {verb} per-unit rankings."))
            r = run(Impact.IMPACT, *paths)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("## Claims made stronger (1)", r.stdout)
        self.assertIn("- L21: ", r.stdout)
        self.assertIn("(dropped: comparable; added: as good as)", r.stdout)


if __name__ == "__main__":
    unittest.main()
