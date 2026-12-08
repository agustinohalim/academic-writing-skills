---
name: scientific-article-writing
description: Workflow for writing a journal article with an AI assistant, from research question to submission and revision — a research gap proven open and new before anything else, a gated article plan, results files as the only source of numbers, a Markdown manuscript as the single source (Word/PDF/LaTeX are exports), section-by-section drafting in a fixed order, machine checks, a reviewer-style self-review, a submission package (cover letter, declarations, suggested reviewers), and responses to reviewers. Use when the user looks for a research gap or works on a paper, manuscript, abstract, cover letter, journal choice, desk rejection, or major/minor revision. Triggers in English and Indonesian — research gap, novelty, paper, article, manuscript, submit, journal, reviewer, rebuttal, revision, abstract, celah riset, kebaruan, artikel, naskah, jurnal, kirim naskah, revisi mayor, revisi minor, tanggapan penelaah, surat pengantar.
---

# Scientific Article Writing

Respond in the user's language; the manuscript itself is in the journal's language. Integrity
rules — no number without a source, no citation from memory — are in `research-integrity` and
apply in full here. Language checks are in `manuscript-proofreading`. A thesis (skripsi, tesis,
disertasi) is written with `thesis-writing`, not this workflow.

## Why this skill exists

The pattern that works: a written plan before any prose, numbers only from results files, a
hostile self-review before submission. The failures it prevents are concrete: an abstract
whose count differs from the body; positive and control windows that overlap so the headline
metric collapses exactly where the main claim is made; a paper desk-rejected twice for framing
before anyone reads the results.

## Derivation

```
research question
      ↓
Gap record           closest papers' limitations · proof still open · what is new
      ↓
Article plan         A decision · B separation from other papers · C outline · D evidence needed
      ↓
scripts + logs  →  results files        (the only source of numbers)
      ↓
manuscript body      Methods → Results → Discussion, no journal yet
      ↓
novelty check        scorecard section A on the drafted body · gap record re-read
      ↓
journal ladder       chosen for the contribution the body actually carries (journal-targeting)
      ↓
front matter         Introduction → Abstract → Title for that journal's readership
      ↓
self-review  →  fixes
      ↓
export (.docx/PDF/LaTeX per journal)  +  submission package
```

The manuscript follows the results, never the reverse. If writing shows the results cannot
carry a claim, **soften the claim or run the experiment** — do not make the sentence cleverer.

## Stages and gates

| Stage | Output | Gate |
|---|---|---|
| 1. Gap, then plan | First a **gap record** (`references/gap-from-limitations.md`): the closest papers' limitations and untested claims quoted from the full text, the search showing the problem is still open, and what the paper adds that is new. Then plan sections A–D, including the **one-sentence contribution** (≤ 30 words, no place or dataset name) and the closest prior work it goes beyond | No plan before the gap record. A paper that only evaluates existing work has nothing new and stops here until it does. Author approves A (question, answer, genre) and B (separation from other papers) before any prose |
| 2. Results | Results files from scripts that were run; logs kept; the failure-mode table (`research-integrity`, `references/en/ai-failure-modes.md`) | Every number and figure in plan D has a source line; no open row on a bug, an unsourced result, a bug reported as a discovery, or Methods that describe what was not run |
| 3. Outline | Section headings + one claim sentence per subsection | Each claim points to a results file |
| 4. Draft | One section per turn. **4a** body: Methods → Results → Discussion, written without a target journal. **4b** novelty check on that body: scorecard section A (`references/pre-submission-scorecard.md`) and the gap record re-read against what the results now show. **4c** journal ladder for the contribution the body carries (`journal-targeting`). **4d** front matter for that readership: Introduction → Abstract → Title, references restyled | Section finished before the next. No journal before 4b passes (section A ≥ 11 of 16, A8 > 0); a body that fails 4b goes back to the plan, not to a journal search |
| 5. Machine checks | `check_manuscript_en.py` (author-year and numbered citation styles), reference verification (Crossref/OpenAlex), retraction check, claim-to-source worksheet against the cited PDFs, statistics recheck (p from test statistics, proportions from counts), n-gram overlap. Scripts in `research-integrity` | Zero heavy findings; every reference verified; no retracted work cited without discussion; every `high` and `sample` claim judged |
| 6. Self-review | Dated review file, reviewer style (`references/self-review.md`) + scorecard (`references/pre-submission-scorecard.md`) | Every critical finding closed or stated in Limitations; scorecard section A ≥ 11 of 16 and A8 > 0 |
| 7. Package | Journal-formatted export, figures, cover letter, portal texts (`references/submission-package.md`) | Author reads the export; all co-authors approve (ICMJE item 3) |
| 8. After submission | Status note in the manuscript head, status board, commit | Manuscript ID recorded |

**Why the abstract comes last:** it is where numbers most often drift from the body, because it
is written from memory of results. Writing it last, from the final Results, closes that path.

**One section per turn.** A manuscript generated in one pass has uniform rhythm, the most
visible sign of machine prose.

**Plan section D — the evidence the paper needs**, three lists, every line with its source:

- **Numbers:** value → results file → script that wrote it.
- **Figures:** the claim the figure carries → results file → script that draws it. A figure
  with no claim is cut; a claim that needs a picture gets one here, not at packaging.
- **Must-cite items:** every dataset, software package (with version), baseline, metric, and
  method built upon, each with its reference (DataCite or Zenodo DOI for data and software).
  These are the citations editors ask for most, and the ones an assistant skips because they
  look obvious.

## Before starting another paper

An assistant makes a draft cheap, so manuscripts in flight multiply faster than good ones.
Organization Science's AI task force reports that its submissions rose 42% after ChatGPT's
release while writing quality declined, with AI-generated writing accounting for nearly all of
the change, and concludes that the system is moving toward "more rather than better research"
(Gartenberg et al., 2026, *Organization Science* 37(3):795–812,
doi:10.1287/orsc.2026.ed.v37.n3).

Before stage 1 of a new paper, count two lists: manuscripts drafted and not yet submitted, and
manuscripts that went through two or more panel rounds without their median significance
rising. If either is long, finishing, submitting, or archiving one of them is usually worth more
than a new gap record. The count informs the author's decision; it is not a gate.

## What decides the score

Reviewers judge **what the paper is about** before how well it is done. In Rubriq's peer-review
scorecard (R-Score), novelty and interest set the range of the overall score and quality only moves it within that
range — so a correct, well-written paper with a local or multi-headed contribution lands in the
middle. The levers, in order: one central contribution; a general question with the study site
as evidence; novelty stated against named prior work; an abstract that is one arc, not a list.
Before all of these: the paper must let the reader do something new. A critique of existing
practice with nothing constructive attached is the usual cause of "importance" or "scope" desk
rejections; what editors and reviewers check, and how to pair a critique with a constructive
result: `references/editor-and-reviewer-criteria.md`.
Details and sources (Mensh & Kording, Gopen & Swan, Swales' CARS, Schimel's OCAR):
`references/story-and-structure.md`.

Each genre (dataset/benchmark, evaluation-practice critique, leakage/confound, method plus
software) has a skeleton that accepted papers share — evidence the gap instead of asserting it,
score the same models under two evaluations, include the cheapest competitor, fence the claim,
and blame the procedure rather than other authors: `references/genre-patterns.md`. Choose the
genre at stage 1 and outline to its skeleton at stage 3.

An **automated language score** (e.g. Research Square's 0–10 language quality score) is a
different thing: it measures readability only. Long sentences, number-dense sentences, noun
stacks, and article errors drive it; see `manuscript-proofreading`.

## Anatomy

Title · authors/affiliations · Abstract · Keywords · (Highlights, Elsevier) · Introduction ·
Related work · Data · Methods (with *Use of AI tools* for Springer) · Results · Discussion ·
Limitations · Conclusion · Statements and Declarations · (Declaration of generative AI,
Elsevier — immediately before References) · References · Figure captions.

What each section must contain: `references/manuscript-anatomy.md`.

**Results subsection titles state the claim**, not the topic: "Balancing the test set makes the
ranking irreproducible", not "Ranking results". A reviewer reading only the table of contents
already knows the findings.

## Hard rules

- **Markdown is the manuscript; Word, PDF, and LaTeX are exports.** Edit the source, re-export.
  Manuscripts rejected and archived are kept unchanged. LaTeX for a journal class:
  `references/submission-package.md`.
- **Compare only with what was compared.** "Outperforms", "improves on", or "better than" a
  cited work only when the results files hold that comparison on the same data and protocol.
  Other recent work is concurrent, complementary, or set in a different setting, and is written
  as such. Work published after the gap search (stage 1) or after submission is concurrent, not
  a baseline: in revision, cite and position it; promise no experiments against it unless the
  editor requires them and the author agrees.
- **Editorial notes in `>` blockquotes**, in any language; exporters and the checker skip them.
- **Visible placeholders** (⬜) for anything uncertain; none may remain at packaging.
- **Target journal's reference style**, not a favourite. Changing journal means restyling every
  reference, then verifying again.
- **Code and derived data released with a DOI** (e.g. Zenodo), version named in the manuscript.
- **No submission without co-author approval, and never on the author's behalf.** The author
  fills in the portal; the assistant prepares copy-paste text.

## Choosing a journal

Choose at stage 4c, after the body is drafted and the novelty check passes — not at stage 1. The
gap and the one-sentence contribution come first; the journal follows from what the results
actually carry. A journal chosen before the results exist is chosen for the contribution the author
hopes for. When the results shrink or change that contribution, the draft gets bridged back to the
old journal's readership with a new opening paragraph, and an editor reads the paper as it is: out of
scope. Writing Methods, Results, and Discussion first costs little, because those sections are the
same in any journal of the field; the readership shapes the Introduction, Abstract, and Title, which
are written last anyway.

Build a target ladder of three or four journals, each tested for fit against recent papers and
verified on the official index list on the day of submission — procedure in `journal-targeting`.
Record the ladder and the reasons in the plan.

- **Re-target when the contribution changes.** If a later result, a re-analysis, or a review changes
  the one-sentence contribution, run 4b and 4c again. Keeping the old journal and rewriting the
  Introduction to reach it is the bridge the fit test rejects.
- **Exception: fixed-date venues.** A conference, a special issue, or a call with a deadline may be
  chosen at stage 1 when the deadline drives the work. Fit is still tested at stage 1, and again at
  4c against the drafted body; if it no longer fits, drop the venue rather than reframe.
- **Length.** Draft the body to the field's usual length; trimming to a journal's limit at 4d is
  cheaper than redrafting for a readership that turned out to be wrong.

## Rejection and revision

- **Desk rejection or a mid external score:** record the reasons, map them to the scorecard
  questions, and decide whether the problem is scope (change journal) or framing (title,
  abstract, Introduction, contribution list) before resubmitting. Mid scores are rarely a
  language problem. Transfer offers and moving down the ladder: `journal-targeting`.
- **Revision:** a response file with one table per reviewer — comment (quoted in full) ·
  response · change in manuscript (section and line). Every changed claim is re-run from
  scripts; no hand-written new numbers. Thank once at the top, then go straight to substance;
  agree when right, disagree with evidence when not. Before sending, check that the letter matches
  the revision:

  ```bash
  python "${CLAUDE_SKILL_DIR}/scripts/check_response.py" response.md --old v1.md --new v2.md --comments reviewer_comments.md
  ```

  The letter may use tables (columns comment · response · change) or comment blocks (one heading
  per comment, such as `### A1`, under optional Reviewer/Editor headings, with bold **Comment**,
  **Response**, and optional **Change** labels), or both; Indonesian Komentar · Tanggapan ·
  Perubahan/Lokasi are accepted, and lines starting with `>` are ignored. A block without a Change
  label is checked on the locations its response names. Heavy: an empty response; a response that
  claims a change but names no location; a cited line (in the revised file) with no changed line
  within two lines; quoted new text that is not in the revision, or was already in the original; a
  paragraph or section the response says it changed in which nothing changed; and, with
  `--comments`, a reviewer comment no row answers. "No change" with a reason is a valid answer, and
  a location named only for context ("as the Conclusion already states") is light. A response letter that promises a change the
  manuscript does not contain is the fastest way to lose a reviewer's trust in the second round.

## When to stop and ask

No gap that is specific, open, and new; plan A/B not approved; results contradict a written claim; overlap with another paper;
target journal, author order, or submit/withdraw decisions; new data needs.

## References

- `references/manuscript-anatomy.md` — required content per section and common failures
- `references/self-review.md` — reviewer-style review before submission
- `references/submission-package.md` — package contents, cover letter, portal checks
- `references/story-and-structure.md` — central contribution, framing, CARS, C-C-C, reader expectations
- `references/pre-submission-scorecard.md` — novelty/research/presentation scorecard before submitting
- `references/editor-and-reviewer-criteria.md` — desk-screen and reviewer criteria, journal exclusion lists, the "solves nothing" trap
- `references/gap-from-limitations.md` — gap from the closest papers' limitations and untested claims; proving it is still open (forward citations, dataset users, the general question); stating what is new
- `references/genre-patterns.md` — skeleton and transferable moves of accepted papers per genre; blame the procedure, not the people
- `references/systematic-review.md` — protocol, two independent screeners (human and agent), kappa and PABAK, PRISMA 2020 flow arithmetic, risk-of-bias tools
- `scripts/search_literature.py` — logged OpenAlex search, forward citations, and references, marked against your library
- `scripts/screening_agreement.py` — agreement between two screeners, conflicts for adjudication, PRISMA counts check, seed studies, near-miss recheck sample
- `scripts/check_response.py` — response letter against the revision: every comment answered, every cited line and quote really changed
- `journal-targeting/references/sources.md` — Elsevier Researcher Academy modules (research design, manuscript preparation, writing skills, finding a journal) mapped to the stages above
