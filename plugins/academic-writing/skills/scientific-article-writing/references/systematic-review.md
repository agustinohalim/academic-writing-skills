# Systematic review and screening

For a paper whose contribution is the review itself: a systematic review, scoping review, or
meta-analysis. A gap search for an empirical paper (`gap-from-limitations.md` §4) is not a
systematic review and does not need this procedure. It must not claim to be one either.

## Before searching

1. **Protocol first, registered.** Question (PICO or its equivalent), eligibility criteria,
   sources, search strings, screening procedure, risk-of-bias tool, and synthesis plan, written
   and registered before screening starts: PROSPERO for health outcomes, OSF Registries
   otherwise. A protocol written after screening cannot show that the criteria were not tuned to
   the results.
2. **Search strings per database, saved verbatim.** PRISMA-S (Rethlefsen et al., 2021) lists what
   to report: every database and platform, the full strings, limits, the date of each search, and
   how duplicates were removed. `scripts/search_literature.py --log` records OpenAlex runs in
   that form; other databases (Scopus, PubMed, GARUDA) are logged by hand in the same table.

## Screening with two independent screeners

Title/abstract screening and full-text screening are each done by **two screeners who do not see
each other's decisions**, with disagreements settled by a third person (the adjudicator).

In AI-assisted work the independence has to be built on purpose:

- Two screeners can be two agents run in separate sessions or as separate subagents, each given
  only the protocol's eligibility criteria and the records, never the other's output. A model
  screening twice in one context is one screener.
- At least one screener, or the adjudicator, is a human author. The adjudicator's decisions are
  the author's decisions and are reported as such.
- **Pilot first.** Both screeners screen the same 50 records, the team compares them and clarifies
  the criteria wording, then screening starts. Report the pilot and the final agreement separately.

Each screener writes a CSV `id,decision[,reason]` (`include`, `exclude`, `maybe`). Then:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/screening_agreement.py" screenerA.csv screenerB.csv --conflicts conflicts.csv
# the adjudicator rules on each row of conflicts.csv and writes adjudicated.csv with header id,decision
python "${CLAUDE_SKILL_DIR}/scripts/screening_agreement.py" screenerA.csv screenerB.csv --adjudicated adjudicated.csv --prisma counts.json
```

The report gives observed agreement, Cohen's kappa, and PABAK (prevalence-adjusted,
bias-adjusted kappa; Byrt, Bishop & Carlin, 1993). Report both: when inclusions are rare, as they
usually are at title/abstract stage, kappa can be low even when the screeners agree on almost every
record. `maybe` counts as include at this stage, so a doubtful record goes on to full text.

Two controls catch screening errors that agreement statistics cannot, because two screeners can
agree on the same mistake:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/screening_agreement.py" screenerA.csv screenerB.csv --adjudicated adjudicated.csv \
    --seeds seeds.csv --recheck-sample 20 --recheck-seed 1 --recheck-out recheck.csv
```

- **Seed studies** (`--seeds`, a CSV with header `id` or `id,note`): papers the team knows belong
  in the review, listed before screening starts — from the protocol, a prior review, or an expert.
  A seed missing from the screened records means the search missed it; a seed excluded in the final
  decision means the criteria or a screener failed. Both are blocking (exit 1). A seed excluded by
  one screener but included in the end is listed, as evidence of that screener's error rate.
- **Near-miss recheck** (`--recheck-sample N`): a reproducible random sample of N final exclusions,
  adjudicated exclusions first, then records a screener marked `maybe`, then the rest, written to
  `--recheck-out` with an empty `recheck_decision` column. A second reader re-screens them blind;
  any include found means the exclusion criteria need another look. Report the sample size and
  what it found. A negative N is a usage error (exit 2).

## The PRISMA 2020 flow diagram

`--prisma counts.json` takes the counts that do not come from screening (records per source,
duplicates removed, reports not retrieved, full-text exclusions by reason), combines them with the
final screening decisions, and checks that the numbers add up: screened = identified − duplicates;
sought for retrieval = screened − excluded; assessed = sought − not retrieved; included =
assessed − excluded with reasons. A diagram whose boxes do not add up is the first thing a
reviewer checks. Report full-text exclusions **with reasons**, one reason per report.

## Risk of bias and synthesis

The risk-of-bias tool follows the design of the included studies, not the journal: RoB 2 for
randomised trials (Sterne et al., 2019), ROBINS-I for non-randomised interventions (Sterne et al.,
2016), QUADAS-2 for diagnostic accuracy (Whiting et al., 2011), PROBAST for prediction models
(Wolff et al., 2019). Two assessors, as for screening.

A meta-analysis is computed by a script from an extraction table, never by the assistant reading
numbers off the papers. The extraction table itself is double-entered or checked line by line
against the PDFs (`research-integrity/scripts/check_claims.py` builds the worksheet for the
claims that cite them).

## What the review may claim

- "No study has…" only within the stated databases, dates, and criteria.
- A pooled estimate only when the studies measure the same thing; otherwise synthesise
  narratively and say why.
- AI use in screening or extraction is disclosed in Methods: which steps, which tool, and how a
  human checked the output (`research-integrity`, "Publisher AI policies").
