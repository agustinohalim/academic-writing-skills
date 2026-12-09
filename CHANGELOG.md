# Changelog

All notable changes to the `academic-writing` plugin. The version is the one in
`plugins/academic-writing/.claude-plugin/plugin.json`. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow semantic versioning.

No git tags exist for versions up to 1.12.0. They were reconstructed from the commit history and
the version bumps in `plugin.json`. From the next release on, each version is tagged `vX.Y.Z`,
which `install.py update --ref vX.Y.Z` can install.

## [1.18.1] — 2026-12-09

### Changed
- `manuscript-review`: new step 6, "The panel you submit on is a first review". After a re-review
  reads READY, run one full panel on the same final text without `impact_review.py`,
  `previous.json` or earlier findings, and name that workspace in the submission file. A re-review
  is guarded against late issues by design, so it is the tool between rounds, not the last word.

## [1.18.0] — 2026-12-08

### Added
- `manuscript-review/scripts/calibration/check_rewrite.py`: checks that a rewrite is presentation-only
  (same printed numbers, citations, reference entries, table rows, headings, and hedge and booster
  counts); differences are heavy, a length change over 15% or a rewrite under 30% changed is light.
- `manuscript-review/scripts/calibration/compare_panels.py --kind repeat|rewrite`: compares two full
  consolidated panels of the same science (a re-run, or a checked rewrite) and reports STABLE or
  MOVED: decision, readiness, desk verdict, counted critical issues, or a science-dimension median
  moving by one point. `references/panel-calibration.md`, "Stability".
- Finding fields `absent` (terms a finding says the manuscript lacks) and `literature_query` (search
  words for missing prior work). Consolidation searches the manuscript for every `absent` term and
  prints where it does appear, under the finding and in a report appendix; absence claims without
  terms are listed as unchecked. `manuscript-review/scripts/grounding/check_literature_leads.py`
  runs each `literature_query` on OpenAlex and writes `literature_leads.md`; a query without hits is
  marked unverified. The five review agents ask for both fields.
- `research-integrity/references/en/ai-failure-modes.md`: seven ways an AI-assisted analysis goes
  wrong before review (bug passing self-reading, citation, unproduced result, shortcut, bug reported
  as discovery, Methods not run, frame-lock), the check for each, and a table filled at the results
  stage. Research-integrity rule 10, the stage 2 gate of `scientific-article-writing`, and the
  supervisor's results stage use it; the main result needs a person's verification before
  submission.
- `scientific-article-writing`, "Before starting another paper": count drafts not yet submitted and
  drafts whose significance has not risen over two panel rounds before opening a new gap record.

### Changed
- `claim_strength.py` gains `hitung_istilah` (term counts); `istilah` is unchanged.
- `calibration/plant_defects.py` reads the manuscript through the shared `calibration/naskah.py`.

## [1.17.0] — 2026-12-06

### Added
- `research-integrity/scripts/check_numbers.py`: every number in the manuscript body must match a
  value in the results files, allowing for rounding, percent against proportion, decimal commas,
  and either minus sign; years, small integers, citations, cross-references, DOIs, versions, and
  code are skipped. Unmatched numbers in the Abstract, tables, and Results are heavy, elsewhere
  light; `<!-- numbers: ignore -->` marks a paragraph of literature numbers.
- `research-integrity/scripts/changed_citations.py`: after a revision, lists reference entries
  added, changed, and removed, and writes a reduced manuscript holding only the paragraphs whose
  citations need re-checking, which `verify_references.py`, `check_retractions.py`, and
  `check_claims.py` read unchanged.
- `manuscript-review/scripts/calibration/` (`plant_defects.py`, `score_planted.py`) and
  `references/panel-calibration.md`: plant known defects (number mismatch, direction flip,
  overclaim, leakage, unsupported generalisation, sample-size mismatch, inconsistent p-value) in a
  copy of a manuscript, run the panel on it blind, and score which defects each role caught.
- `manuscript-review` concession guard: in a re-review, an earlier issue whose quoted passage is
  unchanged in the revision is listed as "Dropped without a text change", not as resolved; the
  five reviewer agents resolve an earlier issue only when the text changed or evidence was added,
  never on the response letter's argument alone.
- `scientific-article-writing/scripts/check_response.py`: the response letter against the
  revision. Every reviewer comment answered, every cited line or section really changed, every
  quoted new passage present in the revision and new; tables (EN or ID headers) and one heading
  per comment are both read.
- `screening_agreement.py`: `--seeds` (known includes must survive screening; a missed or excluded
  seed is blocking) and `--recheck-sample N` (a reproducible sample of final exclusions, near
  misses first, written for a blind second reading).
- `manuscript-proofreading/scripts/style_profile.py` (`build`, `check`): a profile measured from
  the author's own pre-AI texts (sentence length and its variation, paragraph length, hedges,
  boosters, transitions, reporting verbs, first person, em dashes, citation style, passive voice,
  marker words); a draft is compared against the author's own range with light findings only. It
  never rewrites, and the profile stores measures, never sample text.

### Changed
- `claim_check` reads PDFs with `pdftotext` in reading order instead of `-layout`, which
  interleaved the two columns of journal pages on one line; delete old `.txt` caches to benefit.
- `claim_check` exports its citation finder, sentence splitter, content-word filter, and source
  reader for other skills' checkers; `diff_review` matching moved to `issue_matching.py`
  (`diff_review` still re-exports `kata` and `sama`).

## [1.16.0] — 2026-12-06

### Added
- `research-integrity/scripts/check_retractions.py`: OpenAlex `is_retracted` and Crossref update
  notices for every cited DOI; `retracted` is heavy, `concern` and `corrected` are listed.
- `research-integrity/scripts/check_claims.py` (`build`, `report`): a claim-to-source worksheet
  that pairs each citing sentence with the three closest passages of the cited PDF (`pdftotext`
  when installed, else a `.txt` extract), with deterministic priority (abstract, numbers, gaps,
  comparisons) and a one-in-ten sample; unjudged priority claims and `not_supported` /
  `not_in_source` verdicts are heavy.
- `research-integrity/scripts/recheck_statistics.py`: recomputes p from `t`, `F`, `χ²`, `z`, `r`
  allowing for rounding, flags decision errors across .05, rechecks "A of B (x)" proportions, and
  runs GRIM with `--grim`. `prepare_review.py` adds it to `machine.json`.
- `scientific-article-writing/scripts/search_literature.py`: logged OpenAlex search, forward
  citations, and references, marked against your library, retracted works flagged, optional 90-day cache (`--cache`).
- `scientific-article-writing/scripts/screening_agreement.py` and
  `references/systematic-review.md`: two independent screeners, Cohen's kappa and PABAK,
  conflicts for adjudication, PRISMA 2020 flow arithmetic.
- `manuscript-review` re-review: `impact_review.py` writes `previous.json`; reviewers re-check
  earlier issues first and judge "claims made stronger" (claim-strength drift between versions);
  a new issue on unchanged text counts toward the decision and readiness only if critical
  (`decision-rules.md`, "Late issues in a re-review").
- `check_manuscript_en.py`: numbered citation styles (IEEE, Vancouver). Missing entries and
  never-cited entries are heavy; a first citation out of order is light.

### Changed
- `consolidate_review.py`, `impact_review.py`, and `diff_review.py` split into single-purpose
  modules (`review_schema`, `review_workspace`, `verify_quotes`, `decision_rules`,
  `late_findings`, `claim_strength`, `value_changes`, `review_report`); `consolidate_review`
  re-exports the old names, so `thesis-audit/report_audit.py` and existing workflows are unchanged.
- The review scripts exit 2 with one message when a workspace cannot be used or an output cannot
  be written, instead of a traceback; an unreadable previous workspace turns the late-finding
  guard off and is listed as a schema error.
- `prepare_review.py` records a failed machine check as a light finding rather than stopping.
- Submission readiness has an eighth condition, no schema errors: an unreadable role file used to
  count as "ran" while its issues were dropped, and an invalid `machine.json` read as no machine
  finding, so READY could print on a broken panel.

## [1.15.2] — 2026-12-05

### Added
- `agy_agents.py`: rewrites the `tools:` lists of an Antigravity install of this plugin to agy tool
  names (`read_file`, `run_command`, `write_file`, `edit_file`), with `--check` and `--dir`. Run it
  after every `agy plugin install` or update. README section "Antigravity CLI (agy)".

### Fixed
- Correction to 1.15.1: the list form made agy *list* the six agents, not run them. agy refuses to
  start an agent whose `tools:` names any tool missing from its registry, including a list mixing
  Claude Code and agy names, so the agy copy needs agy names; `agy_agents.py` does that.

## [1.15.1] — 2026-12-04

### Fixed
- Agent `tools` fields are YAML lists (`[Read, Grep, Glob, Write]`) instead of comma-separated
  strings. Claude Code accepts both; the Antigravity CLI (`agy plugin install`) loaded none of the
  six agents from the string form, and loads all of them from the list form.

## [1.15.0] — 2026-11-29

### Added
- `manuscript-supervision` skill and `supervisor` agent: a simulated supervisor that reviews each
  drafting stage (plan after the gap check, results, sections, front matter, pre-panel, revision)
  with `lanjut` / `perbaiki` / `berhenti` and at most five directions, answers questions the
  drafting agent may not decide, and records each session in a supervision log. It never edits
  the manuscript and stays out of the `manuscript-review` panel.
- `manuscript-team` skill: drafting as a live Claude Code agent team (experimental feature), with
  a drafter and the supervisor as teammates that message each other mid-task, bounded to three
  questions and two fix rounds per stage, file ownership split so teammates never edit the same
  file, and the review panel kept outside the team. For headless or resumable runs a scripted
  workflow stays the recommended route.

## [1.14.1] — 2026-11-20

### Fixed
- `check_manuscript_en.py`: a combined `## Results and Discussion` section (the SINTA journal
  templates) was read as Discussion, so every result number was reported as "new in the
  Discussion" (257 light findings on one manuscript, 22 after the fix). Inside such a section
  the `###` subsections now decide: one named Discussion or Conclusion is checked, the rest count
  as results.

## [1.14.0] — 2026-11-17

### Added
- `ekspor_naskah.py`: LaTeX output. `--latex` writes a standalone `.tex` (A4, margins, size,
  spacing, language; `report` class with BAB as chapters, `--kelas article` for a paper).
  `--latex-body` writes a body to `\input` into a campus or journal class template, cleaned of
  pandoc-only macros (`\pandocbounded`, `\tightlist`, `alt=`), and prints the packages it needs.
  With `--bib`, `\cite` keys are kept (natbib or biblatex) and the `.bib` is copied beside the
  `.tex`; `--cite citeproc` renders text instead.
- `ekspor_naskah.py`: `--lang id|en` passed to every format (Word spell-check language, citeproc
  terms such as "dan", LaTeX babel); `--auto-number` for engine-numbered captions;
  `--drop-notes` removes `>` editorial notes (article manuscripts); images found relative to
  each chapter's folder.
- `scientific-article-writing`: plan section D lists numbers, figures (claim → results file →
  script), and must-cite items (datasets, software with version, baselines, metrics); rule
  "compare only with what was compared", with later work treated as concurrent; LaTeX
  submission path in `submission-package.md`.
- `manuscript-review`: the devil's advocate checks comparative claims against the Results; the
  domain reviewer checks the must-cite items.
- `verify_references.py`: Indonesian entries not found online get a clickable GARUDA title
  search (`/documents?select=title&q=…`, the site's own form, verified in a browser). SINTA
  still gets the title only: it answers 403 to automated and some foreign or VPN traffic.

### Fixed
- PDF and standalone LaTeX no longer print an engine label in front of a thesis caption
  ("Table 1: Tabel 2.1 …"); citations in an Indonesian document use "dan", not "and".

### Verified
- Real export with pandoc 3.14 and Typst 0.15.1: DOCX (A4, margins, Times New Roman, 1.5
  spacing, Indonesian language tag, embedded image), PDF, standalone LaTeX, and a journal body.
  The generated `.tex` has not yet been compiled with a TeX engine.

## [1.13.0] — 2026-11-17

### Added
- `thesis-writing` skill: drafts skripsi, tesis, and disertasi chapters (Bab I–V) from the
  author's own material, with quantitative, qualitative, mixed-methods, and R&D paths, and
  `ekspor_naskah.py` to export the chapters to DOCX and PDF in the campus format. Covers
  English-language theses too (five- or six-chapter layouts, term map, tense, `[NEED: ...]`
  placeholders, which `thesis-audit` now also flags).
- `research-integrity/scripts/verify_references.py`: checks a reference list against Crossref
  and OpenAlex (DOI resolves, DOI belongs to the cited paper, unlisted works found by
  bibliographic search) and gives Garuda and SINTA pointers for Indonesian sources that need a
  manual check.
- `install.py`: installs the skills for Codex, Gemini CLI, OpenCode (`~/.agents/skills`), or
  any other agent's skills folder. Commands: `install`, `version`, `check-update`, `update`
  (with a backup first), `rollback`, `uninstall`. Python standard library only.
- This changelog.

## [1.12.0] — 2026-11-11

### Changed
- `scientific-article-writing`, `journal-targeting`: the journal is chosen after the drafted
  body (stage 4c). Methods, Results, and Discussion come first, then scorecard section A, then
  the ladder for the contribution the results carry, then Introduction, Abstract, and Title.

## [1.11.1] — 2026-11-02

### Fixed
- `manuscript-proofreading`: in-text citations with a diacritic initial ("Åkesson et al.,
  2024") are matched to their reference entry, so they are no longer reported as uncited.

## [1.11.0] — 2026-10-29 to 2026-11-02

### Added
- `scientific-article-writing/references/gap-from-limitations.md`: find the gap in the closest
  papers' own limitations, and show the problem is still open before claiming it.

### Changed
- Stage 1 is "gap, then plan". The paper must add a finding, method, resource, or decision the
  reader did not have. Scorecard A2 and A8 are scored at stage 1.
- README: workflow flowchart in both languages (`docs/article-workflow.svg`).

## [1.10.0] — 2026-10-16

### Added
- `manuscript-review`: submission readiness gate, separate from the decision (no Reject,
  editor desk verdict `send_to_review`, median significance and originality ≥ 3,
  `journal_fit.md` present, no heavy machine finding, all five roles run).
- `prepare_review.py --fit` copies the target journal's fit evidence into the workspace.
  `diff_review.py` shows readiness before and after a revision.

### Changed
- `journal-targeting`: no same-day resubmission, and transfers get the full fit test. Two
  editorial rejections in a row take the paper off the ladder.

## [1.9.2] — 2026-10-10

### Changed
- `journal-targeting`: index status is checked in Web of Science (Master Journal List, holds)
  and in the publisher's own notices, not only in Scopus.

## [1.9.1] — 2026-10-09

### Changed
- `journal-targeting`: notes from the first real ladder. The Scopus monthly source list covers
  every rung, Scimago can lag on open-access status, and fit is measured with per-journal
  PubMed counts.

## [1.9.0] — 2026-10-09

### Added
- `journal-targeting` skill: a ladder of three or four journals, fit tested against recent
  papers, index status verified on the day of submission, hijacked and predatory journals ruled
  out, metrics explained, and what to do after rejection or a transfer offer.
- Review roles: compliance screen and target-journal fit check.

## [1.8.0] — 2026-10-07

### Added
- `scientific-article-writing/references/genre-patterns.md`: patterns from 34 accepted papers.
- `check_manuscript_en.py`: three light checks (gap asserted without a citation, critique that
  names authors as wrong, "significant" without a test). Review roles and scorecard check the
  genre skeleton.

## [1.7.0] — 2026-10-06

### Added
- `scientific-article-writing/references/editor-and-reviewer-criteria.md`: desk screen and
  reviewer criteria from Elsevier and Springer Nature, journal exclusion lists, and the "solves
  nothing" trap. Scorecard A8 (does the paper let the reader do something new?).

## [1.6.1] — 2026-09-28

### Fixed
- `thesis-audit`: parser handles forms found in a real 2022 thesis ("Surname, et al. Year",
  "Rumusan Permasalahan", lower-case "pada tabel 4.1", 96.67 vs 96,67). New check for caption
  numbers used twice. Guidance for PDF-only theses.

## [1.6.0] — 2026-09-28

### Added
- `thesis-audit` skill: audits a skripsi, tesis, or disertasi as one research chain.
  `prepare_audit.py` runs mechanical checks, the model judges fourteen modules, and
  `report_audit.py` verifies quotes, enforces status and severity rules, and writes the
  supervisor report and student feedback.

## [1.5.0] — 2026-09-28

### Added
- `manuscript-review`: `impact_review.py` (revision impact: values changed in one place but left
  in another, sections edited and not edited) and a `not_assessable` state for questions the
  manuscript gives no material to answer.

## [1.4.1] — 2026-09-28

### Fixed
- `consolidate_review.py`: optional `merges.json` for the same issue raised at different places.
- `check_manuscript_en.py`: "Table 7 of Smith et al. (2014)" is no longer a missing table.

## [1.4.0] — 2026-09-28

### Added
- `manuscript-review` skill: simulated peer review by five independent roles, shipped as plugin
  agents, with quote verification, consensus, scorecard, decision rules, and a re-review diff.
- Unit tests and a GitHub Actions workflow.

### Fixed
- `manuscript-proofreading`: the description was not valid YAML, so the skill had loaded
  without metadata since 1.2.0.

## [1.3.0] — 2026-09-28

### Added
- Two review checklists from K-Dense scientific-agent-skills (MIT, attributed), an
  overstatement check, and tested verdicts on three related skill collections.

## [1.2.0] — 2026-09-28

### Added
- `manuscript-proofreading`: LanguageTool wrapper (`check_grammar_lt.py`), patterns derived from
  blader/humanizer, and a survey of related tools.

## [1.1.0] — 2026-09-28

### Added
- `scientific-article-writing`: story and structure guidance and a pre-submission scorecard.
- `manuscript-proofreading`: light checks for sentence length, number density, noun stacks, long
  abstracts, and new numbers in the Discussion. Notes on errors typical of Indonesian-L1 writers.

## [1.0.0] — 2026-09-28

### Added
- Marketplace and plugin manifests, bilingual README, dual licence (MIT for scripts, CC BY 4.0
  for the rest).
- `research-integrity`, `manuscript-proofreading` (English and Indonesian checkers), and
  `scientific-article-writing` (gated journal-article workflow).
