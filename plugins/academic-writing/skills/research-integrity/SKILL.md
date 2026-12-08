---
name: research-integrity
description: Research and publication integrity for AI-assisted academic work — no numbers without a traceable source, no citations from memory (scripts verify every reference, flag retracted cited works, build a claim-to-source worksheet from the cited PDFs, and recompute reported p-values and proportions), claims sized to evidence, authorship (ICMJE criteria, CRediT roles), conflicts of interest, duplicate/simultaneous submission, publisher AI-use disclosure (Elsevier, Springer Nature), reporting guidelines for ML studies (REFORMS, TRIPOD+AI, PRISMA 2020), health-data access, and Indonesian regulation (Permendikbudristek 39/2021). Use whenever work touches a scientific claim, result number, citation, author list, AI statement, data availability, journal submission, or a "is it OK if…" publication question. Triggers in English and Indonesian — integrity, plagiarism, Turnitin, authorship, co-author, AI disclosure, duplicate publication, integritas akademik, plagiat, kepengarangan, ko-penulis, sitasi, pernyataan AI, publikasi ganda, fabrikasi.
---

# Research Integrity

Respond in the user's language. Indonesian-specific rules are in `references/id/`.

## Why this skill exists

Working with an AI assistant speeds up analysis and drafting, and it opens three failure paths
that stay invisible until too late: **numbers that sound plausible but were never computed**,
**citations that look right but whose DOI belongs to another paper**, and **claims stronger
than their evidence**. Misconduct is judged by the act, not the intent: a fabricated sentence
that reaches a manuscript under the author's name is fabrication by the author.

So the rules below are strict, and an assistant following this skill **declines rather than
guesses**.

## Seven prohibited acts

| Act | What it looks like in AI-assisted work | Prevention |
|---|---|---|
| **Fabrication** | Numbers, tables, quotes, or results not produced by a script or log | Every number traces to a results file, log, or script output |
| **Falsification** | Dropping inconvenient years/sites/patients; changing a data filter between analysis and evaluation | Freeze data filters; report every exclusion with its reason |
| **Plagiarism** | Sentences copied from a PDF while reading; paraphrase too close; reusing one's own published text without citation | n-gram overlap check against cited PDFs before submission; quotes marked with page numbers |
| **Improper authorship** | Names without contribution; contributors without credit; AI listed as author | ICMJE criteria below; AI is never an author |
| **Undeclared conflict of interest** | A co-author wrote papers the manuscript audits or criticises | Declare it |
| **Simultaneous submission** | One manuscript at two journals; a merged paper's parts sent separately | One manuscript, one journal, at a time; keep a status board |
| **Duplicate / salami publication** | The same result sold as a finding in two papers | A written "separation" table in each paper's plan |

## Non-negotiable rules

1. **No number without a source.** The assistant does not write results, sample sizes,
   p-values, AUCs, or percentages it has not read from a results file in this session. If the
   number does not exist yet, write a visible placeholder (e.g. `⬜ number from <script/log>`)
   — `check_manuscript_en.py` treats leftover placeholders as heavy findings. Before the draft
   leaves the author, trace every number back:

   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/check_numbers.py" naskah.md --results Hasil_1.md Hasil_2.md results/
   ```

   Every number in the body must match a value in the results files (`.md`, `.txt`, `.csv`,
   `.json`, `.tsv`; a folder means the files in it). A match allows for rounding (`0.8912` → `0.89`),
   percent against proportion (`81%` ↔ `0.81`), decimal commas in the results (`0,89`), and either
   minus sign; it never allows a loose tolerance. Years, integers up to 10 (`--min-integer`),
   citation brackets, Table/Figure/Section/Eq. numbers, DOIs, URLs, versions, dates, and code are
   skipped. An unmatched number in the Abstract, a table, or a Results section is heavy and exits
   1; elsewhere it is light, because Methods and Introduction legitimately carry design facts and
   numbers from the literature. A paragraph that is meant to hold such numbers can be marked with
   `<!-- numbers: ignore -->` on the line before it.
2. **No citation from memory.** Author, year, title, venue, volume, pages, DOI all come from
   retrieved metadata (Crossref, arXiv, OpenAlex) or the PDF itself. A claim attributed to a
   source is checked against that source. Before a draft goes to a supervisor, reviewer, or
   journal, run the reference list through the checker:

   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/verify_references.py" naskah.md   # .md, .docx, .txt, .bib
   ```

   It looks up every entry in Crossref and OpenAlex. `doi_mismatch` (the DOI belongs to another
   work) and `doi_not_found` are heavy and make it exit 1: fix them first, they are the usual
   trace of a citation written from memory. `partial` means the work is right but the year or
   first author is not. `found` gives a suggested DOI for an entry without one; open it and
   confirm before adding it. `not_found` is not proof of fabrication: many Indonesian journals
   are only in GARUDA or SINTA, which have no public API, so the script prints a GARUDA
   title-search link and the title to search in SINTA by hand. Books, theses, regulations, web pages, and datasets without a DOI are
   `not_checkable_online`, with the route to check them. **`verified` and `found` confirm that
   the work exists and the metadata matches, not that it supports the sentence citing it.**
   No e-mail is sent unless `--mailto` is given; `--offline` only parses.

   Then check that nothing cited has been retracted:

   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/check_retractions.py" naskah.md --cache .refcache.json
   ```

   For every entry with a DOI it reads OpenAlex `is_retracted` (from the Retraction Watch
   database) and the Crossref notices that update that DOI. `retracted` is heavy and exits 1:
   remove the citation, or keep it only to discuss the retraction. `concern` (an expression of
   concern) and `corrected` are listed; cite the corrected version. Entries without a DOI are
   `no_doi`; `error` means the lookup failed, so run again before trusting the list. The script does not search by title, because a fuzzy match could attach another
   paper's retraction.
3. **The source says what the sentence says.** A citation verified as existing can still be cited
   for something it does not say, and that is the error a reviewer who knows the paper catches
   first. Build a claim worksheet from the manuscript and the cited PDFs:

   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/check_claims.py" build naskah.md --sources Referensi/ --out claims/
   ```

   For each citing sentence it finds the cited entry and its file (`--map sources.json`, or a
   file name containing the first author's surname and the year), extracts the text (`pdftotext`
   when installed, otherwise a `.txt` placed next to the PDF), and quotes the three passages that
   share most words and numbers with the sentence. Every `high` claim must be judged: one in the
   Abstract, one with a number, or one stating a gap, a comparison, or what a source found. So
   must the `sample` claims, a deterministic one in ten of the rest. Judge against the passages
   and the source only, never from memory, and fill `verdict` (`supported`, `partial`,
   `not_supported`, `not_in_source`) and `note` in `claims/claims.json`. Then:

   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/check_claims.py" report claims/
   ```

   `not_supported`, `not_in_source`, and unjudged `high`/`sample` claims are heavy. Sources the
   script could not find or read are listed for a manual check; they are unchecked, not passed.

   **After a revision**, check only what the revision touched:

   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/changed_citations.py" naskah_v1.md naskah_v2.md --out recheck.md
   ```

   It lists reference entries added, changed (same DOI or author-year-title, different text), and
   removed, and writes `recheck.md`: the paragraphs that cite a changed entry or that changed and
   cite anything, with the entries they cite. Run `verify_references.py`, `check_retractions.py`,
   and `check_claims.py build` on `recheck.md` instead of the whole manuscript; the commands are
   printed at the end. Numbered styles keep their numbers. The full checks still run before the
   first submission and whenever the reference list was rebuilt.
4. **Reported statistics recompute.** A p-value that does not follow from its test statistic,
   or a proportion that does not follow from its counts, is a typo at best and reads as
   fabrication at worst:

   ```bash
   python "${CLAUDE_SKILL_DIR}/scripts/recheck_statistics.py" naskah.md
   python "${CLAUDE_SKILL_DIR}/scripts/recheck_statistics.py" --grim 3.47 20   # mean of integer data
   ```

   It recomputes p from `t(df)`, `F(df1, df2)`, `χ²(df)`, `z`, and `r(df)`, allowing for rounding
   of the reported statistic, and flags a decision error when the two p-values fall on different
   sides of .05. It also recomputes every "A of B (0.xxx)" and "A/B (x%)". Mismatches are heavy.
   `manuscript-review`'s `prepare_review.py` runs the same check into `machine.json`.
5. **Claims sized to evidence.** "Shows" only for what was tested. A finding from 16 papers
   read is not a finding about 72 papers screened. Negative results are reported.
6. **Dated forecasts are never edited after the data arrive.** Write a separate evaluation.
7. **Health data only from open sources or verified access routes.** Check licence and access
   procedure first; data whose terms forbid redistribution never enter a repository.
8. **No credentials and no large raw data in version control.** Keys live in environment
   variables.
9. **One manuscript, one journal, at one time.**
10. **Failure modes checked at the results stage, by a person for the main result.** A panel
    reads prose, so a bug, a shortcut, or a bug written up as a discovery passes it. Before the
    outline, fill the seven-mode table in `references/en/ai-failure-modes.md`; an open row on a
    bug, an unsourced result, a bug-as-discovery, or Methods that describe what was not run stops
    the stage. The agent that wrote the analysis may run the checks, but before submission a
    person who signs the paper re-runs or reads the code behind the main result and puts their
    name in the table.

## Authorship

**ICMJE — all four required for every author:** (1) substantial contribution to conception or
design, or to acquisition, analysis, or interpretation of data; (2) drafting or critically
revising for important intellectual content; (3) final approval of the version to be published;
(4) agreement to be accountable for all aspects of the work. Partial contributors go in the
Acknowledgements.

**CRediT** (14 roles: Conceptualization, Data curation, Formal analysis, Funding acquisition,
Investigation, Methodology, Project administration, Resources, Software, Supervision,
Validation, Visualization, Writing – original draft, Writing – review & editing) records *what*
each person did. CRediT does not decide who is an author — ICMJE (or the field's criteria) does.

The assistant never adds, removes, or reorders authors, and never guesses ORCIDs or emails.

## Publisher AI policies

Both major publishers agree that **AI cannot be an author** and humans are accountable for every
sentence. They differ on *where* use is disclosed:

| | Elsevier | Springer Nature |
|---|---|---|
| Where | Separate section immediately before References: *Declaration of generative AI and AI-assisted technologies in the writing process* | In **Methods** (or equivalent). Books: preface, introduction, or acknowledgements |
| Content | Tool name, purpose, extent of author oversight | Description of LLM use |
| Exempt | Basic grammar, spelling, and reference-checking tools | *AI-assisted copy editing* of human-written text for readability and grammar |
| Images | Generative AI images not permitted unless part of the research method | Similar |

If AI helped write analysis code or draft prose, disclosure is required at both. Journal-level
policies can be stricter than the publisher's, and these policies change — read the target
journal's guide for authors on the day you prepare the submission.

## Reporting guidelines

Chosen by study type, not by journal. Details and the items most often missed are in
`references/en/reporting-guidelines.md`.

- **REFORMS** (Kapoor, Narayanan et al., *Science Advances* 2024; 32 items) — any ML-based
  science. Its core concern is data leakage.
- **TRIPOD+AI** (Collins et al., *BMJ* 2024; 27 items; replaces TRIPOD 2015) — developing or
  validating a clinical prediction model, regression or ML.
- **PRISMA 2020** — systematic reviews. Screening with two independent screeners, kappa, and
  the flow-diagram arithmetic: `scientific-article-writing/references/systematic-review.md`.

## When to stop and ask

- A sentence needs a number that no results file contains.
- New results contradict a claim already written in the manuscript or abstract.
- A result the draft would call surprising has not been re-run from scratch.
- There are signs the manuscript, or its content, is under review elsewhere.
- Any decision about authorship, author order, or conflicts of interest.
- A health-data source's licence or access route is unclear.
- The target journal's rules contradict the table above.

Say it in one or two sentences, put a placeholder in the manuscript, and continue with work that
does not depend on the answer.

## References

- `references/en/reporting-guidelines.md` — REFORMS, TRIPOD+AI, PRISMA: what reviewers catch
- `references/en/ai-failure-modes.md` — seven ways an AI-assisted analysis goes wrong before
  review, the check for each, and the table filled at the results stage
- `references/id/integritas-akademik-indonesia.md` — Permendikbudristek 39/2021 and textbook
  (buku ajar) requirements, in Indonesian
- `references/sources.md` — official sources for every rule, with the date checked
- `scripts/verify_references.py` — reference list against Crossref and OpenAlex: DOI belongs
  to the entry, metadata agrees, entries without DOI found or routed to a manual check
- `scripts/check_retractions.py` — retraction, expression of concern, and correction notices for
  every cited DOI (OpenAlex `is_retracted`, Crossref update notices)
- `scripts/check_claims.py` — claim-to-source worksheet (`build`) and verdict report (`report`)
- `scripts/recheck_statistics.py` — p from test statistics, proportions from counts, GRIM
- `scripts/check_numbers.py` — every number in the manuscript traced to a results file
- `scripts/changed_citations.py` — after a revision, a reduced manuscript holding only the
  citations to re-check
- `thesis-writing` applies these rules when drafting a skripsi, tesis, or disertasi
