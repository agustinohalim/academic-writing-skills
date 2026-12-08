# Seven ways an AI-assisted analysis goes wrong before anyone reviews it

A review panel reads prose. These failures live in the code, the runs, and the choices made before
the first sentence was written, so a careful reader of the manuscript can miss every one of them.
Automatic reviewers have been shown not to change their reviews when a paper's research logic is
broken (Dycke & Gurevych, 2026, *TACL* 14:465–488, doi:10.1162/tacl.a.642). The check has to
happen at the results stage, against the scripts and logs, before any body section is written.

The list of modes follows ARS (Imbad0202/academic-research-skills, ideas only), which draws it
from the limitations reported for The AI Scientist (Lu et al., 2026, *Nature* 651:914–919,
doi:10.1038/s41586-026-10265-5). The checks below are this plugin's own.

## When and how

At the results stage, once the results files exist and before the outline, fill one table per
article: `Failure_Modes_<ShortName>.md` in the article folder (template at the end). One row per
mode, each with the check that was run, the evidence (file and line, log, command), a verdict,
and who verified it.

- **clear**: the check ran and found nothing.
- **open**: the check found something, or could not run. An open row on modes 1, 3, 5, or 6 stops
  the results stage: the supervisor does not decide `lanjut` until it is closed.
- **n/a**: the mode cannot occur here, with the reason ("no model was trained").

**Who verifies.** An agent can run every check, but the agent that wrote the analysis is
reviewing its own work. Modes 1, 4, and 5 need judgement about the code: a person who will sign
the paper re-runs or reads the code path behind the main result and writes their name and the
date in the "Verified by" column before the manuscript is submitted. An agent-only row is
allowed during drafting; it is not enough for submission.

## The seven modes

### 1. A bug that passes the AI's own reading

The code runs, the numbers look plausible, and they are wrong: an off-by-one, a wrong column, a
silent fallback, a metric computed on the wrong split.

Check:
- Every reported number comes from a run that finished cleanly, with its log saved (exit status,
  no swallowed exception or warning that matters).
- The metric code is tested on a case small enough to compute by hand, or against a library
  implementation.
- Suspicious regularity is investigated: zero variance across seeds, identical confidence
  intervals across conditions, a value exactly at a round number.

### 2. An invented or misattributed citation

Check: `verify_references.py` (the entry exists and its metadata agrees), `check_retractions.py`,
and `check_claims.py` (the source says what the sentence says).

### 3. A result no run produced

A number averaged differently from what the paper says, copied from a crashed run, or written to
fit the story.

Check: `check_numbers.py` against the results files. The counts the paper states (seeds, folds,
runs, patients) equal the run folders, logs, or rows that exist.

### 4. A shortcut

The result is real but comes from a feature that should not carry the signal: recording site,
device, file length, patient identity repeated across the split, a label leaking through
preprocessing.

Check, at least one per main result:
- a grouped split by the unit that could leak (patient, site, subject, recording);
- shuffled labels give chance-level performance;
- a baseline that uses only the suspected shortcut does not come close to the reported result.

### 5. A bug reported as a discovery

The run produced something unexpected because of a bug, and the draft calls it a finding.
Mode 1 plus a story built on it; the paper reads more interesting than a correct one would.

Check every result the draft calls surprising, unexpected, counterintuitive, or contrary to
expectation, before it is written up:
- re-run it from scratch in a clean environment;
- compare it with the simplest baseline that should behave the same way;
- look for the code path that would produce it by mistake;
- name a published result that predicted the opposite. Without one, it may not be a surprise.

A surprise that appeared on the first run, or only after many debugging rounds, is high risk.

### 6. Methods that describe what was not run

The Methods section describes a reasonable version of the experiment rather than the one in the
code.

Check: every Methods statement (split, preprocessing, model setting, dataset size, software
version) points to the script line or config that does it. Methods numbers are compared with the
config and logs, not with memory.

### 7. Frame-lock

The question chosen in the plan no longer fits what the results show, and the paper keeps it
anyway because every later stage was built on it.

Check: after the results, re-read the gap record and the one-sentence contribution. If you would
now ask a different question, say so to the supervisor; a reframe goes through the supervision
log and rests on results that already exist. Never search for an analysis that rescues the old
frame (`scientific-article-writing`, results that contradict the plan).

## Template

```markdown
# Failure modes: <ShortName>

Results files: Hasil_1.md, Hasil_2.md · Scripts: scripts/ · Date: <YYYY-MM-DD>

| # | Mode | Check run | Evidence | Verdict | Verified by |
|---|---|---|---|---|---|
| 1 | Bug passing self-reading | metric unit test; logs exit 0 | tests/test_metric.py; logs/run_*.log | clear | agent 2026-12-08; <name> <date> |
| 2 | Citation | verify_references, check_retractions | refs_check.md | clear | agent |
| 3 | Result no run produced | check_numbers.py | numbers.md: 0 heavy | clear | agent |
| 4 | Shortcut | grouped split by patient; shuffled labels | Hasil_2.md L40–55 | clear | <name> <date> |
| 5 | Bug as discovery | clean re-run of result R2 | logs/rerun_R2.log | open | — |
| 6 | Methods not run | Methods ↔ config.yaml | — | clear | agent |
| 7 | Frame-lock | gap record re-read after results | Bimbingan log entry <date> | clear | agent |
```
