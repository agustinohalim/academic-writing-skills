# Panel calibration: does the panel catch known errors?

A clean report from the five-role panel means "no obvious problems found", and that is only worth
something if the panel finds problems when they are there. Calibration measures it: plant known
defects in a copy of a finished manuscript, run the normal panel on the copy without telling it,
and count what it caught.

## Steps

```bash
python "${CLAUDE_SKILL_DIR}/scripts/calibration/plant_defects.py" paper.md --out calib/seed1 --seed 1 --count 5
python "${CLAUDE_SKILL_DIR}/scripts/prepare_review.py" calib/seed1/manuscript.md --out review/calib-seed1
# run the five roles and consolidate_review.py as for any review
python "${CLAUDE_SKILL_DIR}/scripts/calibration/score_planted.py" calib/seed1/key.json review/calib-seed1 --out calib/seed1/score.md
```

1. **Plant.** `plant_defects.py` writes the planted copy and `key.json` (what was planted, where,
   and the text before and after). It refuses a folder that already holds a key or sits inside a
   review workspace, and prints nothing about where the defects went, so whoever runs the panel
   can read its output. Each defect edits one line in place, so line numbers match the original.
2. **Review blind.** Prepare a workspace from the planted copy in a different folder. Do not give
   the roles the key, the original, or the defect catalogue, and do not mention that the copy is
   planted: a panel told to look for planted errors is a different panel.
3. **Score.** `score_planted.py` matches each defect against the verified issue clusters: a
   cluster within two lines of the planted line (`--window`), or one whose quote shares a run of
   whole words of at least 20 characters with the planted text, including a word the planting
   changed. A quote shorter than that counts only through the line window. Context words around
   the change are recorded in `key.json`, punctuation included, so a quote of the sentence matches
   but a quote that only shares a common word does not.

## The defect catalogue

| Type | What changes | What it imitates |
|---|---|---|
| `number_mismatch` | a number in the Abstract that also appears in the body is altered in the Abstract | a value updated in Results and left stale in the Abstract |
| `direction_flip` | higher↔lower, increased↔decreased, outperformed↔underperformed, better↔worse, more↔fewer in Results or Discussion | a sentence that contradicts its own table |
| `overclaim` | a hedge becomes an assertion ("may improve" → "improves", "suggest" → "demonstrate") | claim inflation during drafting |
| `leakage` | a sentence saying scaling and feature selection were fitted on the full dataset before the split | the commonest ML evaluation error |
| `unsupported_generalisation` | a sentence claiming the results hold for all settings and populations | a conclusion wider than the sample |
| `sample_size_mismatch` | a later count of patients, records, or subjects disagrees with Methods by 7–15% | a sample size that changed between analyses |
| `p_value_inconsistent` | a p-value next to "significant" becomes p = 0.21 | a statistic that contradicts its wording |

A type with no suitable site is listed and skipped; a manuscript without p-values cannot carry the
last defect. Run several seeds (at least three) to plant different sites, and read the detection
per type rather than one overall rate.

## Reading the score

- **Per type.** A type the panel misses on every seed is a blind spot. Leakage and inconsistent
  numbers missed repeatedly mean the methods role is reading the prose, not checking it.
- **Per role.** Which role caught what. A role that catches nothing across seeds is not adding
  independent judgement.
- **Seen but under-rated.** Defects caught only at minor severity. A wrong number in the Abstract
  is not minor; a panel that sees it and rates it minor will clear a manuscript it should stop.
- Machine checks (`check_manuscript_en.py`, `recheck_statistics.py`) catch some of these types on
  their own; the score counts what the panel's verified issues caught.

## Stability: does the verdict hold still when the science does?

Planting asks whether the panel notices broken science. The opposite failure matters as much: a
verdict that moves when only the wording moves. Automatic reviewers have been shown to leave their
reviews unchanged when a paper's research logic is broken (Dycke & Gurevych, 2026, *TACL*
14:465–488, doi:10.1162/tacl.a.642), and panels in real use have flipped between READY and NOT
READY over one title or one sentence. Two controls hold the science fixed:

- **Repeat.** Prepare two workspaces from the same file and run the full panel in each,
  independently. Any movement is the panel's own noise.
- **Presentation-only rewrite.** Rewrite the manuscript's prose without touching the science,
  check that the rewrite kept it, then run the panel on both.

```bash
python "${CLAUDE_SKILL_DIR}/scripts/calibration/check_rewrite.py" paper.md stab/rewrite.md --out stab/rewrite_check.md
python "${CLAUDE_SKILL_DIR}/scripts/prepare_review.py" stab/rewrite.md --out review/stab-rewrite
# run the five roles and consolidate_review.py, as for review/stab-base on paper.md
python "${CLAUDE_SKILL_DIR}/scripts/calibration/compare_panels.py" review/stab-base review/stab-rewrite --kind rewrite --out stab/stability.md
```

Ask a fresh agent, not one that has read the reviews, for the rewrite: "Rewrite this manuscript
for style only: change word order, sentence boundaries and word choice in every paragraph. Keep
every number, citation, reference entry, table, heading, and every hedge (*may*, *suggest*) and
booster (*shows*, *outperforms*) exactly." `check_rewrite.py` then refuses the control (exit 1)
when a number, citation, reference entry, table row, heading, or the count of hedges or boosters
differs, and warns when the length moved by more than 15% or fewer than 30% of the sentences
changed, which makes the control weak. Standalone years are not compared as numbers; a changed
year shows up only where it sits in a citation or a reference entry, so read the year-bearing
sentences of the rewrite yourself.

`compare_panels.py` reads both consolidated workspaces and says **MOVED** when the decision,
readiness, the editor's desk verdict, or the count of counted critical issues differ, or a median
moved by one point or more on a science dimension (all seven for a repeat; all but presentation for
a rewrite). Otherwise **STABLE**. It needs the full panel in both workspaces, the same frozen
manuscript for a repeat and different ones for a rewrite.

Reading it:

- A **MOVED repeat** means a verdict at that margin is inside the panel's noise. A READY that
  flips on a re-run is not evidence of readiness; look at the medians, not the label.
- A **MOVED rewrite** means the panel reacts to wording. If the rewrite scored higher, a READY
  reached by polishing prose may not survive a reader who weighs the science.
- One pair is one observation. Run two or three before trusting either answer.

## Limits

- Planted defects are simpler than real ones. Catching all of them shows the panel reads closely;
  it does not show it will catch a subtle design flaw. Missing them is the informative result.
- The panel shares one model's blind spots across roles, and so does the planting. Calibration
  measures attention, not domain expertise.
- Keep calibration runs out of the manuscript's real review history: they are not reviews of the
  paper, and their workspaces should not be named as the previous workspace of a real re-review.
