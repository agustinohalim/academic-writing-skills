---
name: manuscript-proofreading
description: "Proofreading and copy-editing for academic text in Indonesian (EYD Edisi V, KBBI, italic foreign terms, \"Anda\" register) and English (journal manuscripts) — runs deterministic checkers first (scripts/check_manuscript_en.py for English manuscripts, scripts/periksa_gaya.py for Indonesian machine-prose patterns), then reads in layers: consistency of numbers and terms, sentences, spelling and punctuation, formatting. Corrects errors without rewriting the author's voice. Use when asked to proofread, copy-edit, check spelling or grammar, tidy up, check before submission or printing, or when text \"sounds AI-written\"; also when a document, chapter, or manuscript is declared finished. Triggers in English and Indonesian — proofread, copy-edit, grammar, spelling, sunting, koreksi, periksa ejaan, periksa bahasa, rapikan, EYD, KBBI, terasa seperti tulisan AI."
---

# Manuscript Proofreading

Respond in the user's language. Language-specific rules: `references/id/ejaan-eyd-v.md` for
Indonesian, `references/en/academic-english.md` for English.

## Why this skill exists

Proofreading with an AI assistant has two proven traps.

**The editor who rewrites.** Paraphrasing tools "improve" prose on every pass, and the first
casualties are the things that must not move: tables, section labels, figure numbers, code,
defined terms. Editing here is therefore **narrow and traceable**: fix errors, do not replace
the author's voice.

**A clean checker taken as proof of good prose.** A pattern checker only proves that the
patterns it knows are absent. Authors develop their own tics — a word used fifteen times in
14,000 words — that no list contains. The rest has to be read.

## Principles

1. **Fix, don't rewrite.** Every edit has a nameable reason: misspelling, wrong number,
   ambiguity, banned pattern, inconsistency. "Sounds better" is not a reason.
2. **Structure is untouchable.** Metadata tables, section headings, figure/table numbers,
   exercise numbers, code blocks, identifiers, and editorial notes stay exactly as they are.
3. **Content does not change through editing.** Findings that touch content — a wrong number,
   an overclaim — are reported, not silently fixed (see `research-integrity`).
4. **Locked files are not edited**: archived submissions, dated forecasts, deliberately broken
   teaching files, exported `.docx`/`.pdf` (edit the source instead).
5. **Printed code is run** if an edit touches a code block or its output.

## Layers

Work top-down; errors in upper layers make lower-layer work wasted.

| Layer | What | Tool |
|---|---|---|
| 0. Machine | Banned patterns, leftover placeholders, abstract numbers, citations, table/figure references | `check_manuscript_en.py` (English), `periksa_gaya.py` (Indonesian) |
| 1. Consistency | Same number everywhere; one term per concept; file names, figure numbers | Read + search |
| 2. Sentences | Ambiguity, missing subject, uniform rhythm, words repeated > 3 per 1,000 | Read aloud |
| 3. Spelling and punctuation | EYD V / KBBI; one English variant (British or American) | References |
| 4. Formatting | Italics for foreign terms, bold, lists, dashes, spacing | Read |

## Running the checkers

```bash
# English manuscript (Markdown)
python "${CLAUDE_SKILL_DIR}/scripts/check_manuscript_en.py" manuscript.md
python "${CLAUDE_SKILL_DIR}/scripts/check_manuscript_en.py" --heavy --no-markers draft.md

# Grammar and spelling (optional; Java 17+, `pip install language_tool_python`)
python "${CLAUDE_SKILL_DIR}/scripts/check_grammar_lt.py" manuscript.md

# Indonesian prose
python "${CLAUDE_SKILL_DIR}/scripts/periksa_gaya.py" bab_02.md
python "${CLAUDE_SKILL_DIR}/scripts/periksa_gaya.py" --semua --berat     # all .md under the working folder
```

Python 3.10+, standard library only. Both exit with status 1 on **heavy** findings, which must
reach zero before a document is called finished. **Light** findings are read one by one — some
are correct as written (a table naming a student mistake is not the author's puffery). In
Indonesian files, `<!-- gaya:abaikan -->` on the preceding line silences a legitimate case.

`check_manuscript_en.py` expects `## Abstract` and `## References` headings, reads paragraphs
rather than lines, and skips `>` blockquotes (use them for editorial notes). "Table N has a
caption but is never cited" is a real error: typesetters place a table near its first citation.
Citations are matched in either style: author-year, or numbered (IEEE, Vancouver: `[1]`, `[2, 5]`,
`[3–7]` against References entries starting `[n]`, `n.` or `n)`). Numbered mode starts once the
body cites at least three distinct numbers; a first citation out of order is a light finding,
since numbered styles number references in order of first citation.

**Adding patterns.** A tic found while reading goes into the checker — `scripts/pola/claudish_id.json`
for Indonesian, `KATA_MESIN` in `check_manuscript_en.py` for English — not into memory. Do not
replace the Indonesian rule file with a translated English list; Indonesian machine prose has its
own patterns.

### Your own style as the yardstick (optional)

```bash
python "${CLAUDE_SKILL_DIR}/scripts/style_profile.py" build paper2021.docx thesis_ch2.md essay.pdf --out my_style.json
python "${CLAUDE_SKILL_DIR}/scripts/style_profile.py" check draft.md --profile my_style.json
```

The pattern lists above say what machine prose looks like in general. A style profile says what
**your** prose looks like, measured from texts you wrote yourself before AI tools were involved:
sentence length and how much it varies, paragraph length, hedges, boosters, sentence-initial
transitions, reporting verbs, first person, em dashes, narrative versus parenthetical citations,
passive voice (English), and a list of machine-prose marker words. `check` compares a draft with
the range across your samples and lists where it falls outside: a rhythm more uniform than any of
your texts, transitions at a rate you never reach, marker words you never use. Light findings
only; exit 0 whenever it runs.

It is a checker, not a rewriter: it never edits a file and never proposes a replacement sentence,
because rewriting toward a profile is how a humanizer works, and the author revises in their own
words. Use only samples you wrote without AI assistance — a profile built from AI-assisted text
measures the thing it is meant to catch. At least three samples and 3000 words; fewer gives a
warning, because the range is too thin to mean much. The profile stores measures and file names,
never sample text, so it can be kept with the project. `.docx` is read directly; `.pdf` needs
`pdftotext` (else give a `.txt`); in both, and in `.txt`, running headers, page numbers, headings,
and table cells are dropped before measuring. English and Indonesian are detected automatically.
The narrative-citation share compares like with like only when samples and draft use the same
citation style; a numbered journal paper has no narrative citations to compare.

## Output

Small edits (≤ 10, no content change): edit directly, then list each change — line,
before → after, one-word reason (spelling / number / pattern / consistency).

Large edits, or someone else's file (co-author, submitted manuscript): **do not edit**. Produce
the same list and let the author decide.

Re-run the checkers afterwards. Rebuild derived files (`.docx`, `.pptx`, PDF) from source.

## When to stop and ask

- The needed edit changes meaning, a number, or a claim.
- A term differs from the source document it derives from — which one is right?
- The file belongs to a co-author or has already been submitted.
- The author deliberately uses a non-standard form (a quote, a named mistake, field jargon).

## References

- `references/id/ejaan-eyd-v.md` — EYD V and KBBI rules most often missed (Indonesian)
- `references/en/academic-english.md` — numbers, tenses, terminology, claims, tone
- `references/en/related-tools.md` — other open checkers and agent skills, what each is good for, conflicts with research conventions
- `scripts/check_manuscript_en.py`, `scripts/check_grammar_lt.py`, `scripts/periksa_gaya.py`, `scripts/pola/claudish_id.json`
- `scripts/style_profile.py` (with `scripts/profil_gaya/`) — your own style profile, light findings only
