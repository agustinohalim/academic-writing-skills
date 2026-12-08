# academic-writing-skills

**English** · [Bahasa Indonesia](#bahasa-indonesia)

A Claude Code plugin for academic writing with an AI assistant: research integrity, bilingual
proofreading (English and Indonesian) with deterministic checkers, and a gated workflow for
journal articles. Built by a lecturer in Indonesia for his own teaching and research, and
generalised for anyone.

## Skills

| Skill | What it does |
|---|---|
| `research-integrity` | No number without a source, no citation from memory (scripts check every reference against Crossref and OpenAlex, flag retracted cited works, pair each citing sentence with the cited source's text, and recompute reported p-values and proportions), claims sized to evidence, and a seven-mode check of the analysis at the results stage (bugs, shortcuts, a bug reported as a discovery, Methods that describe what was not run) with a person verifying the main result. Authorship (ICMJE, CRediT), conflicts of interest, duplicate submission, Elsevier and Springer Nature AI-disclosure rules, REFORMS / TRIPOD+AI / PRISMA, and Indonesian regulation (Permendikbudristek 39/2021). |
| `manuscript-proofreading` | Fix errors without rewriting the author's voice. Runs two checkers, then reads in layers. Indonesian: EYD Edisi V, KBBI, italic foreign terms. English: numbers, tenses, terminology, claims. |
| `scientific-article-writing` | Research gap → plan → results files → Markdown manuscript → self-review → submission package → revision, with an approval gate at each stage. No plan until the gap is shown to be specific, still open, and new. |
| `journal-targeting` | Where to submit so the paper lands in an indexed journal: a ladder of three or four journals chosen after the drafted results settle the contribution, fit tested against recent papers, index status verified on the official Scopus lists on the day of submission, hijacked and predatory journals ruled out, metrics read correctly (CiteScore percentile vs SJR quartile), and the path after rejection or a transfer offer. Maps Elsevier Researcher Academy modules to each stage. |
| `manuscript-review` | Simulated pre-submission peer review by five independent roles (editor, methods, domain, presentation, devil's advocate). Every finding quotes the manuscript; a script rejects quotes that are not there, merges findings raised by several roles, scores seven dimensions, applies fixed decision rules, and diffs a revision against the earlier review. Calibration scripts measure whether the panel catches planted errors and whether its verdict holds still on a re-run or a wording-only rewrite; absence claims and suggested literature are checked against the manuscript and OpenAlex. |
| `thesis-audit` | Audits a skripsi, tesis, or disertasi (Indonesian or English, .docx or Markdown) as one research chain. A script runs mechanical checks (rumusan masalah ↔ tujuan ↔ kesimpulan, citations ↔ daftar pustaka with "dkk.", Tabel/Gambar N.M, abstract numbers); the model judges fourteen modules; a second script verifies quotes, enforces status and severity rules, and writes a supervisor report, a student feedback sheet, and defence questions. |
| `thesis-writing` | Drafts a skripsi, tesis, or disertasi (or an English-language thesis, Chapter 1 to 5/6) with its author, Bab I to V, from the author's own material. Campus-guide profile first, then a chain map (rumusan ↔ tujuan ↔ metode ↔ kesimpulan), then one chapter at a time: proposal Bab III → II → I; final Bab IV from results files → V → revise the frame → abstrak last. Quantitative, qualitative, R&D / system development, and mixed-method paths. A script exports the chapters to DOCX, PDF, and LaTeX in the campus format. |
| `manuscript-supervision` | A simulated supervisor (promotor, pembimbing) for multi-agent drafting: reviews each stage (plan after the gap check, results, each section, front matter, the whole draft before the panel, each revision) with continue / fix / stop and at most five concrete directions, answers questions the drafting agent may not decide, and keeps a supervision log as its memory. Ships as the `supervisor` agent. |
| `manuscript-team` | Drafting as a live Claude Code agent team (experimental): the drafter and the supervisor are teammates that message each other mid-task, with three questions and two fix rounds per stage at most, split file ownership, and the review panel kept outside. Interactive sessions only; use a scripted workflow for headless runs. |

Skills activate automatically from their descriptions, in English or Indonesian. You can also
call them directly: `/academic-writing:research-integrity`.

## How the article workflow works

![Journal article workflow: stage 1 finds a gap that is specific, open and new, then stages 2 to 8 run from results to submission](docs/article-workflow.svg)

Stage 1 comes before any writing. The gap comes from the closest papers' own limitations and
untested claims, read in full, and a recorded search shows the problem is still open. The paper must
also add something new: a finding, method, resource, or decision the reader did not have.
Re-evaluating existing work alone does not count. If no candidate passes, change the question or
the data before going on. Procedure: `scientific-article-writing/references/gap-from-limitations.md`.

The prose comes after the results, so the Introduction and Abstract are written last, from what the
analysis actually showed. The panel in stage 6 can send a draft back. A desk rejection for
originality or significance sends the paper back to stage 1, not to a language edit.

### Review workflow (Python 3.10+, standard library only)

```bash
python prepare_review.py paper.md --out review/2026-10-01     # workspace, numbered lines, machine checks
# five reviewer agents write review/2026-10-01/findings/<role>.json
python consolidate_review.py review/2026-10-01                 # verify quotes, consensus, scorecard, report.md
python impact_review.py review/2026-10-01 review/2026-10-20    # after revision: stale values, sections edited
python diff_review.py review/2026-10-01 review/2026-10-20      # after revision: resolved / open / new
```

In a re-review, `impact_review.py` leaves `previous.json` in the new workspace. Reviewers then
re-check the earlier issues first and judge every claim the revision made stronger; consolidation
counts a new issue raised on text the revision did not touch only if it is critical, so the
goalposts do not move between rounds. The reverse also holds: an earlier issue whose quoted
passage is still unchanged is reported as "dropped without a text change", not resolved, because
a reviewer talked out of an issue by the response letter has not seen it fixed.

To find out whether the panel catches errors at all, plant known defects in a copy and score it:

```bash
python calibration/plant_defects.py paper.md --out calib/seed1 --seed 1 --count 5   # planted copy + key.json
# run the panel on calib/seed1/manuscript.md from a workspace that does not contain key.json
python calibration/score_planted.py calib/seed1/key.json review/calib-seed1          # caught per defect, type, role
```

And whether its verdict holds still when only the wording changes (or on a plain re-run):

```bash
python calibration/check_rewrite.py paper.md stab/rewrite.md        # rewrite kept every number, citation, table, hedge
python calibration/compare_panels.py review/base review/rewrite --kind rewrite   # STABLE or MOVED
```

Reviewers cannot search, and can be wrong about the manuscript. A finding that says something is
missing lists its terms in `absent`, and consolidation prints where the manuscript does mention
them. Suggested prior work carries a `literature_query`, which
`python grounding/check_literature_leads.py review/2026-10-01` runs on OpenAlex; a query with no
hits is marked unverified.

The reviewer roles ship as plugin agents (`review-editor`, `review-methods`, `review-domain`,
`review-presentation`, `review-devils-advocate`) so they can run in parallel and independently.
The flow was designed after studying the review pipelines in K-Dense scientific-agent-skills,
Imbad0202 academic-research-skills, and bahayonghang academic-writing-skills; the revision-impact
check and the not-assessable state follow ideas in ARKANAALZAIR thesis-debugger; the code and text
here are original.

### Thesis audit (Python 3.10+, standard library only)

```bash
python prepare_audit.py skripsi_budi.docx --level skripsi --out audit/budi/2026-10-01   # convert, machine checks, chain
# the model writes audit/budi/2026-10-01/audit.json (fourteen modules)
python report_audit.py audit/budi/2026-10-01                                         # verify, reconcile, report.md + feedback.md
```

`thesis-audit` also takes its framing from thesis-debugger; where that skill asks the model to
reconcile its own counts, here `report_audit.py` does it and refuses an audit that does not add up.

### Checkers (Python 3.10+, standard library only)

- `check_manuscript_en.py` — English Markdown manuscripts: abstract numbers missing from the
  body, citations without references and vice versa (author-year or numbered, IEEE/Vancouver),
  tables/figures never cited, leftover placeholders, and machine-prose patterns.
- `check_grammar_lt.py` — optional LanguageTool grammar/spelling pass (Java 17+, `pip install language_tool_python`).
- `periksa_gaya.py` + `pola/claudish_id.json` — Indonesian prose: essay-style openers, empty
  throat-clearing, rhetorical questions, puffery, wrong register, repeated emphasis words.

```bash
python check_manuscript_en.py paper.md
python periksa_gaya.py bab_02.md
python style_profile.py build my_2019_paper.pdf thesis_ch2.docx essay.md --out my_style.json
python style_profile.py check draft.md --profile my_style.json
```

`style_profile.py` measures the author's own writing from texts written before AI tools
(sentence length and its variation, transitions, hedges, citation style, passive voice, marker
words) and reports where a draft falls outside that range. Light findings only: it is a checker,
not a rewriter, and the profile keeps measures, never the sample text.

### Thesis export (Python 3.10+, pandoc)

```bash
python ekspor_naskah.py bab/ --out Skripsi_Budi --docx --pdf     # A4, 4-4-3-3 cm, Times New Roman 12, 1.5 spacing by default
python ekspor_naskah.py bab_1.md bab_2.md bab_3.md --out Proposal --docx --draft --bib pustaka.bib --csl apa.csl
python ekspor_naskah.py bab/ --out Skripsi --latex --bib pustaka.bib           # standalone .tex, \cite keys kept
python ekspor_naskah.py manuscript.md --out Submit_RSE/body --latex-body --bib refs.bib --lang en --auto-number --drop-notes
```

The Markdown chapters are the source; Word, PDF, and LaTeX are exports. The script refuses to
export while `[PERLU: ...]`, `[NEED: ...]`, or `⬜` placeholders remain, unless `--draft`. PDF
goes through LibreOffice when installed, otherwise pandoc with Typst or LaTeX. `--latex` writes
a standalone `.tex` in the campus format; `--latex-body` writes a body to `\input` into a journal
or campus class template, cleaned of pandoc-only macros, with the `.bib` copied beside it and the
packages it needs printed. Captions keep the chapter numbers written in the text (Tabel 2.1)
unless `--auto-number`.

### Reference check (Python 3.10+, standard library only)

```bash
python verify_references.py naskah.md            # .md, .docx, .txt, .bib; finds the reference list
python verify_references.py skripsi.docx --out cek_pustaka.md --cache cek.json
```

Each entry is looked up in Crossref and OpenAlex. `doi_mismatch` (the DOI belongs to another
work) and `doi_not_found` are heavy. An entry without a DOI gets a suggested DOI only when
title, year, and first author agree. GARUDA and SINTA have no public API, so Indonesian entries
not found online get a GARUDA title-search link and the exact title to search in SINTA. Books, theses, and regulations are
routed to the catalogue or issuing body instead of failing for lacking a DOI. No e-mail is sent
unless you pass `--mailto`.

### Retractions, claims, and statistics (Python 3.10+, standard library only)

```bash
python check_retractions.py naskah.md --cache .refcache.json                 # retracted cited works are heavy
python check_claims.py build naskah.md --sources Referensi/ --out claims/    # claim-to-source worksheet
python check_claims.py report claims/                                        # after verdicts are filled in
python recheck_statistics.py naskah.md                                       # p from t/F/χ²/z/r, proportions from counts
python recheck_statistics.py --grim 3.47 20                                  # mean of integer data
python check_numbers.py naskah.md --results Hasil_1.md results/              # every number traced to a results file
python changed_citations.py naskah_v1.md naskah_v2.md --out recheck.md       # after revision: only changed citations
```

`check_retractions.py` reads OpenAlex `is_retracted` and Crossref update notices for every cited
DOI. `check_claims.py` pairs each citing sentence with the three closest passages of the cited PDF
(`pdftotext` when installed, otherwise a `.txt` next to the PDF); the judge fills the verdicts, and
high-priority claims (abstract, numbers, gaps, comparisons) plus a fixed one-in-ten sample must be
judged. `recheck_statistics.py` flags p-values that do not follow from their test statistic and
decision errors across .05; `manuscript-review` runs it into `machine.json`. `check_numbers.py`
matches every number in the body to a results file, allowing for rounding and percent against
proportion; an unmatched number in the Abstract, a table, or Results is heavy. `changed_citations.py`
writes a reduced manuscript with only the citations a revision added or changed, so the three
checks above re-run on what changed.

### Literature search and screening (Python 3.10+, standard library only)

```bash
python search_literature.py cites <DOI or OpenAlex W-id> --log search_log.md --library refs.bib
python search_literature.py search "deep learning ECG versus standard ECG measurements" --from-year 2018 --log search_log.md
python screening_agreement.py screenerA.csv screenerB.csv --conflicts conflicts.csv
python screening_agreement.py screenerA.csv screenerB.csv --adjudicated adjudicated.csv --prisma counts.json \
    --seeds seeds.csv --recheck-sample 20 --recheck-out recheck.csv
python check_response.py response.md --old v1.md --new v2.md --comments reviewer_comments.md
```

`search_literature.py` queries OpenAlex (search, forward citations, references), appends a
PRISMA-S-style row to the search log, marks works already in your library, flags retracted works,
and with `--cache` reuses responses for 90 days. `screening_agreement.py` gives observed agreement, Cohen's kappa,
and PABAK for two independent screeners, writes conflicts for adjudication, and checks that the
PRISMA 2020 flow counts add up; known includes (`--seeds`) must survive screening, and a
reproducible sample of exclusions (`--recheck-sample`) goes to a blind second reader.
`check_response.py` checks a response letter against the revision: every reviewer comment
answered, every cited line or section really changed, every quoted new passage present and new.

## Install

```
/plugin marketplace add agustinohalim/academic-writing-skills
/plugin install academic-writing@academic-writing-skills
```

Or from a shell: `claude plugin marketplace add agustinohalim/academic-writing-skills`, then
`claude plugin install academic-writing@academic-writing-skills`.

To enable it for everyone working in a project, add to the project's `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "academic-writing-skills": {
      "source": { "source": "github", "repo": "agustinohalim/academic-writing-skills" }
    }
  },
  "enabledPlugins": { "academic-writing@academic-writing-skills": true }
}
```

Update later with `/plugin marketplace update academic-writing-skills`.

### Other agents (Codex, Gemini CLI, OpenCode, and others)

The skills are plain Agent Skills folders, so other agents can read them. `install.py` (Python
3.10+, standard library only) copies them into the agent's skills folder, replaces Claude Code's
`${CLAUDE_SKILL_DIR}` with the real path, and puts the five reviewer roles inside
`manuscript-review/agents/` so the review runs them one at a time where subagents are not available.

```bash
git clone https://github.com/agustinohalim/academic-writing-skills.git
cd academic-writing-skills
python install.py install                          # ~/.agents/skills: Codex, Gemini CLI, OpenCode
python install.py install --target gemini          # ~/.gemini/skills (also: opencode, claude)
python install.py install --project path/to/repo   # path/to/repo/.agents/skills
python install.py install --dest ~/.hermes/skills  # any other agent's skills folder
```

Install into one folder only: OpenCode also reads `~/.claude/skills` and `~/.agents/skills`, and
Gemini CLI reads `~/.agents/skills`, so a second copy shows every skill twice. In Claude Code,
use the plugin above instead.

The installed copy carries its own updater in `.academic-writing/`, so no clone is needed later:

```bash
python ~/.agents/skills/.academic-writing/install.py check-update   # read-only
python ~/.agents/skills/.academic-writing/install.py update         # backup first, then replace
python ~/.agents/skills/.academic-writing/install.py rollback          # again to step further back; --list, --to <id>
python ~/.agents/skills/.academic-writing/install.py uninstall
```

`update` downloads the latest `main` (or a tag with `--ref v1.13.0`), extracts it safely, checks
that every skill is present and the version is not older, and backs up the current copy first
(`%LOCALAPPDATA%\academic-writing-skills\backups` on Windows,
`~/.cache/academic-writing-skills/backups` elsewhere). It only touches this family's folders. What
changed in each version: [CHANGELOG.md](CHANGELOG.md).

### Antigravity CLI (agy)

`agy plugin install <path-to>/plugins/academic-writing` converts the Claude Code plugin, skills and
agents included. The agents keep Claude Code tool names, which agy refuses to start (`tool "Read"
not found in registry`); a list mixing both name sets fails the same way. After every agy install
or update, rewrite the installed copies to agy tool names:

```bash
python agy_agents.py           # ~/.gemini/config/plugins/academic-writing/agents
python agy_agents.py --check   # exit 1 if any agent still names a Claude tool
```

The plugin's own agent files stay in Claude Code form.

## Caveats

- Publisher AI policies and Indonesian credit rules change. `references/sources.md` records when
  each was checked; verify against the source before you submit.
- The checkers narrow the reading, they do not replace it. A clean run means the known patterns
  are absent, not that the prose is good.

## License

Code in `plugins/**/scripts/`: MIT. Everything else: CC BY 4.0. See `LICENSE`.

Third-party: `scientific-article-writing/references/third-party/k-dense/` contains two checklists
from [K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills),
MIT, © 2025 K-Dense Inc. (licence included in that folder). Pattern ideas from
[blader/humanizer](https://github.com/blader/humanizer) (MIT). The scope of `thesis-writing`,
the reference check, and the multi-agent installer with updater follows ideas in
[Nbill27/academic-writing-skills](https://github.com/Nbill27/academic-writing-skills) (MIT); the
code and text here are original. The rules on comparative claims and concurrent work, the
must-cite list, and the figure plan in the article plan follow ideas in
[google-research/paper-orchestra](https://github.com/google-research/paper-orchestra)
(Apache 2.0); no code or prompt text is reused. The re-review guard against moved goalposts, the
retraction check, the claim-to-source worksheet, claim-strength drift, the logged literature
search, and two-screener agreement were prompted by the feature list of
[Imbad0202/academic-research-skills](https://github.com/Imbad0202/academic-research-skills)
(CC BY-NC 4.0); they were designed and written here from scratch, and no code or text is reused.

---

## Bahasa Indonesia

Plugin Claude Code untuk menulis karya ilmiah bersama asisten AI: integritas riset, proofreading
dwibahasa (Indonesia dan Inggris) dengan pemeriksa otomatis, dan alur kerja artikel jurnal
bergerbang. Disusun seorang dosen di Indonesia untuk pengajaran dan risetnya sendiri, lalu
diumumkan supaya bisa dipakai siapa pun.

### Skill

| Skill | Isinya |
|---|---|
| `research-integrity` | Tidak ada angka tanpa asal, tidak ada sitasi dari ingatan (skrip memeriksa setiap rujukan ke Crossref dan OpenAlex, menandai karya yang ditarik, memasangkan kalimat bersitasi dengan teks sumbernya, dan menghitung ulang nilai p serta proporsi), klaim sebesar buktinya, dan pemeriksaan tujuh mode gagal analisis di tahap hasil (galat kode, jalan pintas, galat yang dilaporkan sebagai temuan, Metode yang tidak dijalankan) dengan hasil utama diverifikasi manusia. Kepengarangan (ICMJE, CRediT), konflik kepentingan, pengajuan jamak, kebijakan AI Elsevier dan Springer Nature, REFORMS / TRIPOD+AI / PRISMA, dan Permendikbudristek 39/2021. |
| `manuscript-proofreading` | Memperbaiki kesalahan tanpa mengganti suara penulis. Pemeriksa otomatis dulu, lalu pembacaan berlapis. Indonesia: EYD Edisi V, KBBI, istilah asing miring. Inggris: angka, *tenses*, istilah, klaim. |
| `scientific-article-writing` | Celah riset → rencana → berkas hasil → naskah Markdown → tinjauan mandiri → paket kirim → revisi, dengan gerbang persetujuan di tiap tahap. Rencana tidak ditulis sebelum celahnya terbukti spesifik, masih terbuka, dan baru. |
| `journal-targeting` | Memilih jurnal agar naskah terbit di jurnal terindeks: tangga tiga–empat jurnal yang dipilih sesudah hasil yang ditulis menetapkan kontribusinya, kecocokan diuji pada naskah terbitan terbaru, status indeks diverifikasi di daftar resmi Scopus pada hari pengiriman, jurnal bajakan dan predator disingkirkan, metrik dibaca dengan benar (persentil CiteScore vs kuartil SJR), serta langkah setelah penolakan atau tawaran transfer. Memetakan modul Elsevier Researcher Academy ke tiap tahap. |
| `manuscript-review` | Simulasi telaah sebelum kirim oleh lima peran terpisah (editor, metode, bidang, penyajian, *devil's advocate*). Setiap temuan mengutip naskah; skrip menolak kutipan yang tidak ada, menggabungkan temuan yang diangkat beberapa peran, memberi skor tujuh dimensi, menerapkan aturan keputusan tetap, dan membandingkan revisi dengan telaah sebelumnya. Skrip kalibrasi mengukur apakah panel menangkap cacat tanaman dan apakah putusannya tetap pada jalan ulang atau tulis ulang yang hanya mengganti kata; klaim "tidak ada" dan saran pustaka dicek ke naskah dan OpenAlex. |
| `thesis-audit` | Audit skripsi, tesis, atau disertasi (Indonesia atau Inggris, .docx atau Markdown) sebagai satu rantai riset. Skrip memeriksa hal mekanis (rumusan masalah ↔ tujuan ↔ kesimpulan, sitasi ↔ daftar pustaka termasuk "dkk.", Tabel/Gambar N.M, angka abstrak); model menilai empat belas modul; skrip kedua memverifikasi kutipan, menegakkan aturan status dan keparahan, lalu menulis laporan pembimbing, lembar umpan balik mahasiswa, dan pertanyaan sidang. |
| `thesis-writing` | Menyusun skripsi, tesis, atau disertasi (juga tesis berbahasa Inggris, Chapter 1 sampai 5/6) bersama penulisnya, Bab I sampai V, dari bahan penulis sendiri. Profil dari pedoman kampus dulu, lalu peta rantai (rumusan ↔ tujuan ↔ metode ↔ kesimpulan), lalu satu bab sekali jalan: proposal Bab III → II → I; naskah akhir Bab IV dari berkas hasil → V → revisi bingkai → abstrak terakhir. Jalur kuantitatif, kualitatif, R&D / pengembangan sistem, dan campuran. Skrip mengekspor bab ke DOCX, PDF, dan LaTeX sesuai format kampus. |
| `manuscript-supervision` | Promotor/pembimbing simulasi untuk penulisan multi-agen: meninjau tiap tahap (rencana sesudah uji celah, hasil, tiap bagian, bagian depan, naskah utuh sebelum panel, tiap revisi) dengan putusan lanjut / perbaiki / berhenti dan paling banyak lima arahan konkret, menjawab pertanyaan yang bukan wewenang agen penulis, dan menyimpan buku log bimbingan sebagai ingatannya. Tersedia sebagai agen `supervisor`. |
| `manuscript-team` | Penulisan sebagai tim agen Claude Code yang hidup (eksperimental): penulis dan promotor menjadi anggota tim yang saling berkirim pesan di tengah tugas, paling banyak tiga pertanyaan dan dua putaran perbaikan per tahap, kepemilikan berkas dipisah, dan panel penelaah tetap di luar tim. Hanya untuk sesi interaktif; untuk jalan tanpa pengawasan pakai workflow berskrip. |

Skill aktif otomatis dari deskripsinya, baik Anda menulis dalam bahasa Indonesia maupun Inggris,
dan menjawab dalam bahasa Anda. Bisa juga dipanggil langsung: `/academic-writing:manuscript-proofreading`.

### Cara kerja alur artikel

![Alur artikel jurnal: tahap 1 mencari celah yang spesifik, terbuka, dan baru, lalu tahap 2 sampai 8 berjalan dari hasil sampai pengiriman](docs/article-workflow.svg)

Tahap 1 mendahului semua penulisan. Celah diambil dari batasan dan klaim tak teruji makalah
terdekat, yang dibaca penuh, lalu pencarian yang tercatat menunjukkan masalahnya masih terbuka.
Naskah juga harus menambahkan sesuatu yang baru: temuan, metode, sumber daya, atau keputusan yang
belum dimiliki pembaca. Mengevaluasi ulang karya yang sudah ada saja tidak cukup. Bila tidak ada
calon yang lolos, ubah pertanyaan atau datanya sebelum lanjut. Prosedurnya ada di
`scientific-article-writing/references/gap-from-limitations.md`.

Prosa ditulis sesudah hasil, jadi Pendahuluan dan Abstrak ditulis terakhir, dari apa yang benar-benar
ditunjukkan analisis. Panel di tahap 6 dapat mengembalikan draf. Penolakan editor karena orisinalitas
atau signifikansi mengembalikan naskah ke tahap 1, bukan ke penyuntingan bahasa.

### Memasang

```
/plugin marketplace add agustinohalim/academic-writing-skills
/plugin install academic-writing@academic-writing-skills
```

Untuk mengaktifkannya bagi semua orang di satu proyek, tambahkan blok `extraKnownMarketplaces`
dan `enabledPlugins` seperti contoh di atas ke `.claude/settings.json` proyek itu.

**Agen lain (Codex, Gemini CLI, OpenCode, dan lainnya).** `python install.py install` menyalin
skill ke `~/.agents/skills`; `--target gemini|opencode|claude`, `--project <folder>`, atau
`--dest <folder>` untuk agen lain. Salinan terpasang membawa pembaruannya sendiri:
`python ~/.agents/skills/.academic-writing/install.py check-update`, lalu `update`, `rollback`,
atau `uninstall`. Pasang di satu folder saja agar skill tidak muncul dua kali. Rinciannya di
bagian Install versi Inggris; perubahan tiap versi di [CHANGELOG.md](CHANGELOG.md).

**Cek rujukan.** `python verify_references.py naskah.md` (juga .docx dan .bib) mencocokkan setiap
entri daftar pustaka ke Crossref dan OpenAlex. `doi_mismatch` (DOI milik karya lain) dan
`doi_not_found` harus diperbaiki dulu. GARUDA dan SINTA tidak punya API publik, jadi entri
Indonesia yang tidak ditemukan diberi tautan pencarian judul di GARUDA dan judul persis untuk
dicari manual di SINTA.

**Retraksi, klaim, statistik, pencarian.** `check_retractions.py` menandai karya terkutip yang
ditarik; `check_claims.py build` lalu `report` memasangkan setiap kalimat bersitasi dengan
petikan terdekat dari PDF sumbernya untuk dinilai; `recheck_statistics.py` menghitung ulang nilai
p dari statistik uji dan proporsi dari hitungannya; `search_literature.py` mencatat setiap
pencarian OpenAlex ke log; `screening_agreement.py` menghitung kappa dan PABAK dua penyaring
untuk tinjauan sistematis, memeriksa studi benih (`--seeds`), dan menarik sampel eksklusi untuk
dibaca ulang (`--recheck-sample`). `check_numbers.py` menelusuri setiap angka naskah ke berkas
hasil; `changed_citations.py` menyisakan sitasi yang berubah sesudah revisi untuk diperiksa ulang;
`check_response.py` mencocokkan surat tanggapan dengan revisinya (setiap komentar dijawab, setiap
baris atau kutipan yang disebut memang berubah). Contoh perintahnya ada di bagian versi Inggris.

**Telaah dan gaya.** Dalam telaah ulang, isu lama yang teks kutipannya tidak berubah dicatat
"dibatalkan tanpa perubahan teks", bukan selesai. `calibration/plant_defects.py` dan
`score_planted.py` menanam cacat yang diketahui dalam salinan naskah lalu menghitung berapa yang
ditangkap panel. `style_profile.py` mengukur gaya penulis dari tulisannya sendiri sebelum memakai
AI dan melaporkan bagian draf yang keluar dari rentang itu; temuan ringan saja, tanpa menulis ulang.

**Ekspor skripsi.** `python ekspor_naskah.py bab/ --out Skripsi --docx --pdf` (perlu pandoc)
menggabungkan bab Markdown dan mengekspornya ke DOCX/PDF dengan A4, margin 4-4-3-3 cm, Times New
Roman 12, spasi 1,5 sebagai bawaan yang bisa diubah. Ekspor ditolak selama masih ada penanda
`[PERLU: ...]`, kecuali dengan `--draft`. `--latex` menulis `.tex` mandiri sesuai format kampus;
`--latex-body` menulis isi untuk ditempel ke templat LaTeX kampus atau jurnal, dengan kunci
`\cite` dipertahankan dan `.bib` disalin ke sampingnya.

### Catatan

- Kebijakan AI penerbit dan ketentuan angka kredit berubah. Periksa sumber resminya sebelum
  mengirim; tanggal pemeriksaan tercatat di `references/sources.md`.
- Pemeriksa mempersempit pembacaan, tidak menggantikannya.

### Lisensi

Kode di `plugins/**/scripts/`: MIT. Selebihnya: CC BY 4.0. Lihat `LICENSE`.
