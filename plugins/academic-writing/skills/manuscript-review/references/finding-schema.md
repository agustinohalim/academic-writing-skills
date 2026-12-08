# Finding Schema

Each role writes one file, `findings/<role>.json`, in the review workspace:

```json
{
  "role": "methods",
  "reviewer_profile": "Evaluates spatial and temporal validation in remote-sensing ML",
  "summary": "Two or three sentences: the role's overall judgement.",
  "scores": {
    "originality": 3, "rigour": 2, "evidence": 3, "argument": 3,
    "presentation": 4, "literature": 3, "significance": 3
  },
  "strongest_counterargument": "devils-advocate only: the best argument against the main claim",
  "findings": [
    {
      "id": "M1",
      "title": "Normalisation statistics computed before the train/test split",
      "severity": "critical",
      "dimension": "rigour",
      "line": 214,
      "quote": "All features were standardised using the mean and standard deviation of the full dataset.",
      "problem": "What is wrong and why it matters for the claim.",
      "fix": "What the author should do, concretely.",
      "confidence": "high"
    }
  ]
}
```

| Field | Rule |
|---|---|
| `scores` | All seven dimensions, integers 1–5. 3 = typical for a solid submission to the target journal |
| `severity` | `critical` (a main claim may be wrong or unsupported) · `major` (a reviewer will certainly require it) · `minor` (improves the paper) |
| `dimension` | One of `originality`, `rigour`, `evidence`, `argument`, `presentation`, `literature`, `significance` |
| `line` | From `manuscript_numbered.md`; the script corrects it if the quote is found elsewhere |
| `quote` | **Exact** text copied from the manuscript, 8–300 characters, from a single paragraph. Markdown bold and backticks may be dropped. Findings whose quote is not found are set aside |
| `problem` | Why it matters, in terms of the paper's claims |
| `fix` | An action. "Clarify" alone is not a fix |
| `confidence` | `high` / `medium` / `low` — how sure the role is that this is a real problem |
| `absent` | Optional. 1–5 search terms (3+ characters) the finding says do not appear in the manuscript, e.g. `["confidence interval", "95% CI"]` |
| `literature_query` | Optional. A search string of 2–15 words describing missing prior work, e.g. `"spatial cross-validation crop yield remote sensing"`; never a title or an author |

Findings about something **absent** (a missing baseline, a missing limitation) quote the sentence
where it should appear or the claim it undermines, and list the terms in `absent`.
`consolidate_review.py` searches the manuscript for each term; a term that is there is printed
under the finding ("the manuscript mentions … at L…") and in an appendix, because a reviewer who
says something is missing can be wrong. A finding that claims an absence without `absent` terms is
listed as unchecked.

A finding about missing prior work carries `literature_query`. The roles have no search tools, so
`scripts/grounding/check_literature_leads.py <workspace>` runs each query on OpenAlex after consolidation and writes
`literature_leads.md`; a query with no hits is reported as unverified, and no citation is added for
it.

## Desk decision (editor role only)

Required in `findings/editor.json`:

```json
"desk_decision": {"verdict": "desk_reject",
                  "reason": "Readers of <journal> need a usable method; this reports a benchmark flaw only."}
```

`verdict` is `send_to_review` or `desk_reject`; `reason` is the editor's two-minute judgement on
title, abstract, Introduction, and fit. A missing or malformed desk decision is a schema error,
and the report then marks the manuscript not ready to submit.

## Not assessable

Optional top-level list, next to `findings`:

```json
"not_assessable": [
  {"question": "Is the test split by patient rather than by recording?",
   "missing": "the manuscript does not describe how records were assigned to splits"}
]
```

Use it when a question in the role's remit cannot be answered from the manuscript at all.
It is not a finding and does not affect the decision; the report lists it so that silence is not
read as a pass. If the absence itself is a defect a journal reviewer would raise, write a finding
instead (or as well). Each entry needs both `question` and `missing`.
