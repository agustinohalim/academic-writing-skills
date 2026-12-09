---
name: manuscript-review
description: Simulated pre-submission peer review of a Markdown manuscript by a panel of five independent roles — editor/journal fit, methods and statistics, domain and literature, presentation, and devil's advocate — with every finding tied to an exact quote and line, quotes verified by script, consensus detected across roles, a seven-dimension scorecard, a rule-based decision, a revision roadmap, and a re-review diff after revision. Use before submitting a paper, after a desk rejection or a mid external score, or to check a revision against an earlier review. Triggers in English and Indonesian — review my paper, peer review, referee report, simulate reviewers, pre-submission review, re-review, telaah naskah, tinjau naskah, simulasi penelaah, telaah sebelum kirim, telaah ulang revisi.
---

# Manuscript Review

Respond in the user's language; findings quote the manuscript in its own language.

## Why this skill exists

A self-review done in one pass by one voice finds what that voice already believed. Journals
use several reviewers with different jobs because each catches a different class of problem: the
editor asks whether the paper matters to this readership, the methods reviewer whether the
numbers can be trusted, the domain reviewer whether it is new, the devil's advocate whether the
main claim survives its strongest objection. This skill reproduces that division of labour and
adds what human panels lack: every finding must quote the manuscript exactly, and a script
throws out findings whose quote is not there.

It does not replace real reviewers, and its scores are not a prediction of acceptance.

## Flow

```
prepare_review.py  →  workspace (frozen copy, numbered lines, sections, machine findings)
        ↓
panel: five roles, each reading independently, each writing findings/<role>.json
        ↓
consolidate_review.py  →  quote verification · consensus clusters · scorecard · decision · report.md
        ↓
author revises  →  prepare_review.py again (new folder)  →  panel  →  consolidate
        ↓
impact_review.py old new  →  stale values · declared changes · sections edited / not edited
        ↓
diff_review.py old new  →  resolved · dropped without a text change · still open · not re-checked · new
```

### 1. Prepare

```bash
python "${CLAUDE_SKILL_DIR}/scripts/prepare_review.py" manuscript.md --out review/<YYYY-MM-DD> --fit Target_Journals.md
```

`--fit` copies the fit test for the journal the paper is going to (`journal-targeting` step 2:
aims sentence, three recent similar papers, topic count) into the workspace as `journal_fit.md`.
The editor role judges fit against it. Without it, fit is not assessable and the report marks
the manuscript not ready to submit; a review run before the target is chosen is fine, but the
review that clears submission must have it.

The workspace freezes the manuscript (SHA-256 recorded), numbers its lines, maps headings to
line ranges, and runs `check_manuscript_en.py` from `manuscript-proofreading`. Heavy machine
findings become submission blockers in the report. Put the workspace next to the manuscript,
not in the plugin folder.

### 2. Configure the panel

Read the manuscript once and write a short `PANEL.md` addition naming, for each role, the
concrete expertise it should take — "a reviewer who evaluates spatial cross-validation in
remote-sensing ML", not "a methods expert" — and the target journal if known. Show it to the
author and adjust before running the roles. Role definitions: `references/roles.md`.

### 3. Run the roles independently

Each role reads `manuscript_numbered.md` and writes `findings/<role>.json` following
`references/finding-schema.md`. **Roles must not see each other's output before writing their
own** — independence is what makes agreement meaningful.

- If this session can run subagents, run the five plugin agents in parallel:
  `review-editor`, `review-methods`, `review-domain`, `review-presentation`,
  `review-devils-advocate`. Give each the workspace path and the panel note for its role.
- Otherwise run them one at a time in this session, writing each file before reading the next
  role's definition, and never re-opening earlier role files.

Rules every role follows: quote exactly (copy text, never paraphrase into the quote field); one
problem per finding; severity by consequence (`critical` = a main claim may be wrong or
unsupported; `major` = a reviewer will certainly require it; `minor` = improves the paper);
say what to do in `fix`; no invented references, numbers, or facts about the field — if a
missing reference is suspected, describe what kind of work is missing instead of naming one.
A question the manuscript gives no material to answer goes in `not_assessable`, not in a
finding and not silently dropped.

### 4. Consolidate

```bash
python "${CLAUDE_SKILL_DIR}/scripts/consolidate_review.py" review/<YYYY-MM-DD>
```

The script merges findings automatically only when they quote the same passage. Different
roles often raise **the same issue at different places** (the abstract's claim, the Discussion's
restatement, the Limitations paragraph); word overlap cannot tell those from distinct issues
reliably. So after the first run, read all role files together and write
`review/<date>/merges.json` — a list of groups of `"role:id"` that are the same issue:

```json
[["editor:X6", "methods:M5", "devils-advocate:X7"], ["methods:M1", "devils-advocate:X5"]]
```

Merge only when a single fix would answer every member. Then run the script again. The file
stays in the workspace, so the merge decisions are visible and can be challenged; unknown IDs
are reported as errors. In the first real run (a 6,300-word manuscript, 65 findings) this
changed the result from 56 clusters with 8 consensus issues to 38 clusters with 15.

Then read `report.md` with the author. **Read the readiness table first.** It is printed above
the decision because it answers a different question: the decision says how much revision the
paper needs; readiness says whether the editor of the named journal is likely to send it to
reviewers. "Major revision" with NOT READY means: do not submit — fixing more issues will not
change the editor's verdict; the contribution, its framing, or the journal must change
(`scientific-article-writing` scorecard section A, `journal-targeting`). The author may still
submit; the report must not be read as clearance.

 Findings "set aside" had quotes not found in the
manuscript: check whether the reviewer misquoted (fix and re-run) or hallucinated (discard).
The "Not assessable" section lists questions a role could not answer because an input was
absent (no split procedure, no code link); those are unchecked, not passed, and a clean report
with a long list there is weaker than it looks.
Decision rules and scorecard: `references/decision-rules.md`.

### 5. Re-review after revision

Prepare a **new** workspace on the revised manuscript, then map what the revision touched before
any role runs:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/impact_review.py" review/<old> review/<new> [--change "OLS=SEM"]
```

It writes `impact.md` into the new workspace: values the author swapped in place (`81%` → `78%`,
`OLS` → `SEM`) that still appear elsewhere, every line still holding an `OLD` from a declared
`--change`, and which sections were edited and which were not. A value changed in Results and
left in the Abstract is the commonest revision error, and it is mechanical — fix those before
the panel spends time on them. Roles read `impact.md` when it exists, so they look hardest at
claims in unedited sections that rest on edited ones. The script catches literal leftovers only;
a sentence that still says "improves" after the number turned negative is the roles' job.

`impact.md` carries two more sections:

- **Earlier issues to re-check first.** Every critical and major cluster from the earlier review,
  fixed before anyone reads the revision. Roles check these first. This is the re-review's
  pre-committed criteria list.
- **Claims made stronger.** Sentences whose wording moved from hedged to assertive between the
  versions ("comparable" → "as good as", "suggests" → "shows"). For each one, either restore the
  earlier wording or write in the revision notes why the evidence now carries the stronger claim.
  A claim that grows during revision without new evidence is how a panel that passed one round
  fails the next.

The script also writes `previous.json` into the new workspace, naming the old one. Then run the
roles again (all of them, or at least the ones that raised critical or major issues),
consolidate, then:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/diff_review.py" review/<old> review/<new>
```

Issues whose roles did not run again are reported as *not re-checked*, never as resolved.

**An issue is resolved by a change, not by an argument.** An earlier issue that no reviewer raises
again, while the passage it quoted stands unchanged in the revision, is listed as *dropped without
a text change*, not as resolved, critical and major first. Reviewers can be talked out of an issue
by the response letter; the guard makes that visible. Either the revision added evidence
elsewhere (then say where in the response letter) or the issue is still there. The five reviewer
agents follow the same rule: an earlier issue counts as resolved only when its text changed or new
evidence was added. The section does not change the exit status; if the revised copy in the new
workspace cannot be read, the check is skipped with a note.

**Late issues do not move the goalposts.** When the previous workspace is known (`previous.json`,
or `consolidate_review.py <new> --previous <old>`), consolidation marks a new issue *late* when
its quoted passage was already in the manuscript, unchanged, when the earlier **full** panel read
it, and no earlier issue matches it. Late major and minor issues are listed in their own section
and do not count toward the decision or readiness. Late **critical** issues still count: a wrong
main claim is wrong whenever it is spotted. Without this rule each panel round can find
something new in text nobody touched, so the decision moves for reasons unrelated to the
revision, and the author is drawn into round after round. Fix late issues when they are cheap;
otherwise answer them in the response letter. Nothing is late against a partial earlier panel,
because it did not read everything. Rules: `references/decision-rules.md`, "Late issues in a
re-review". If the previous workspace cannot be read, the report says "late-finding guard not
applied" among the schema errors and every issue counts as usual.

Exit status of the three scripts: 0 done; 1 schema errors (report still written); 2 the
workspace cannot be used (`consolidate_review.py` on a folder `prepare_review.py` did not make,
`diff_review.py` on a workspace not consolidated yet, an earlier `findings_final.json` that cannot
be read) or an output that cannot be written.

### 6. The panel you submit on is a first review

A re-review is built to stop revision rounds from chasing new issues: it starts from the earlier
issues, and late issues do not count. That makes it the right tool between rounds and the wrong
one for the last word, because a journal reviewer reads the paper once, with no list and no
guard. When a re-review reads READY, run one more full panel on the same final text as a first
review: a new workspace from `prepare_review.py` (with `--fit` for the target journal), no
`impact_review.py`, no `previous.json`, no earlier findings in `PANEL.md`. Name that workspace
in the submission file.

- Same verdict: submit. Its new major issues are what reviewers are likely to raise; draft the
  answers now, in the response notes, instead of opening another revision round.
- READY turns NOT READY: the re-review's READY came from the guard, not from the paper. Treat the
  first review as the answer.

On one manuscript (December 2026) a re-review and a later first review of the same
frozen text both read READY with the same medians, but the first review counted 27 major issues
against the re-review's 18, including the ones about run dates and unverified checker verdicts
that a journal reviewer would raise. One observation; the rule costs one panel and removes the
doubt.

## What the author does with the report

Work the revision roadmap from the top. Consensus issues first; a critical issue from a single
role deserves a direct answer (fix it or explain why it does not apply) because journal
reviewers raise exactly those. Scores that the roles disagree on (range ≥ 2) mark places where
the paper reads differently to different readers — usually a framing problem.

## Limits

- **Clearing the panel is not clearing the editor.** Readiness lowers the odds of a desk
  rejection; it does not predict acceptance. Calibrate against real outcomes: record the
  readiness table and median significance in the submission file each time, and compare with
  the decision that comes back.

- One model playing five roles shares one set of blind spots. Treat consensus as "likely", not
  "certain", and a clean report as "no obvious problems", not "ready". To measure what the panel
  misses, plant known defects in a copy and score the panel on it
  (`scripts/calibration/plant_defects.py`, `score_planted.py`; `references/panel-calibration.md`).
  To measure whether a verdict holds still when the science does, run the panel twice on the same
  file, or on a presentation-only rewrite checked by `scripts/calibration/check_rewrite.py`, and
  compare with `scripts/calibration/compare_panels.py`. A READY that flips on a re-run or a rewrite
  sits inside the panel's noise.
- Roles cannot search and can be wrong about the manuscript. A finding that claims something is
  missing names its terms in `absent`, and consolidation prints where the manuscript does mention
  them; suggested prior work carries a `literature_query` that
  `scripts/grounding/check_literature_leads.py <workspace>` runs on OpenAlex. A suggestion with no
  hits is unverified and is never turned into a citation.
- The skill checks the manuscript against itself. Its machine checks recompute reported test
  statistics and proportions (`research-integrity/scripts/recheck_statistics.py`), but it does not
  verify that references exist or are retracted, check claims against their sources (all three:
  `research-integrity`), rerun analyses, or check data.
- Do not upload confidential or embargoed manuscripts to external services to run this; it runs
  locally on the Markdown file.

## References

- `references/roles.md` — what each role examines and the questions it must answer
- `references/finding-schema.md` — the JSON each role writes
- `references/decision-rules.md` — how clusters, scores, and the decision are computed
- `references/panel-calibration.md` — planted-defect test (does the panel catch known errors) and
  stability controls (does the verdict hold still on a re-run or a presentation-only rewrite)
- `scientific-article-writing/references/pre-submission-scorecard.md`,
  `story-and-structure.md`, `editor-and-reviewer-criteria.md`, and `third-party/k-dense/*` —
  checklists the roles draw on
