# Retrieval results: BM25 baseline (embeddings not run yet)
Pool: 4,536 passages (3,764 old + 772 DailyMed). n = 21 annotated questions (9 earlier + 12 new q22-q33). Not comparable with the earlier 3 of 9 (n and pool differ). q22-q33 were written after reading the passages: they are development questions, not held-out. Embedding runs (when added) use precomputed query vectors: only questions already encoded can be evaluated; a live chain needs query encoding at run time or cached vectors (decided later).
Date of run: 2026-11-27. Code: `src/pharmeazor/retrieve/evaluate.py` (develop 1cea8a3).
Passages: `data/cache/passages.jsonl` (4,536 passages, built 2026-11-26 by M1 from
develop 1cea8a3, SHA-256 512a40cd3772798a1be52f273902bb35e4f70e8813e17a3c2ae64677cad0797d;
private, not committed).
Command: `PYTHONPATH=src python src/pharmeazor/retrieve/evaluate.py eval/questions.jsonl data/cache/passages.jsonl`

## Set and limits (read first)

- **Set type: development.** 21 annotated questions (9 from the first list + q22-q33,
  which were written after reading the passages). Nothing here is held-out.
- Metric: a reference passage is among the BM25 top-3. Results are "X of n".
- **Only the "no filter" row is realistic** (the system works from the raw question).
  The other three rows are **oracle**: the drug and the category come from the
  annotation, not from the system.
- A hit with a pool of 3 passages or fewer is guaranteed by the pool size, not a
  retrieval success. Such hits are counted separately ("non-trivial" = pool > 3).
- The category scope of the tool has no `interactions` category, and it only looks in
  ANPP for posology, contraindications and indications. Questions whose reference is
  Pharm'Net (q22, q23), DailyMed (q32) or ANSM (q30, q31) are therefore not covered by
  the scoped modes. This is a limit of the tool, not a measure of BM25.
- The drug filter does not narrow ANSM: its `drug_name` is "interactions (all drugs)".
- This baseline is not comparable with the earlier "3 of 9" figure: the question set
  grew (9 to 21) and the passage file grew (3,764 to 4,536, DailyMed added).

## Summary (top-3, n = 21, development set)

| Mode | Hits | Non-trivial hits (pool > 3) | Type |
|---|---|---|---|
| No filter | 7 of 21 | 7 | realistic |
| Drug filter | 7 of 21 | 7 | oracle |
| Category scope | 13 of 21 | 13 | oracle |
| Drug filter + category scope | 16 of 21 | 8 | oracle |
| Embeddings (any mode) | not run | not run | not run |
| Hybrid (any mode) | not run | not run | not run |

By source, "no filter": ANPP 4 of 12, ANSM 1 of 2, DailyMed 0 of 1, ministry 1 of 4,
Pharm'Net 1 of 2.
By source, "drug filter + category scope" (oracle): ANPP 11 of 12, ANSM 1 of 2,
DailyMed 0 of 1, ministry 4 of 4, Pharm'Net 0 of 2.

## Per question (hit / pool)

Modes in order: no filter, drug, scope, drug + scope. `Y` = hit, `-` = miss.

| Question | Source | No filter | Drug | Scope | Drug + scope |
|---|---|---|---|---|---|
| q01 | ministry | - / 4536 | - / 143 | Y / 334 | Y / 89 |
| q02 | ministry | - / 4536 | - / 108 | Y / 334 | Y / 27 |
| q03 | anpp | - / 4536 | - / 104 | Y / 12 | Y / 2 |
| q07 | anpp | Y / 4536 | Y / 119 | Y / 26 | Y / 7 |
| q08 | anpp | - / 4536 | - / 70 | - / 11 | Y / 1 |
| q09 | ministry | Y / 4536 | Y / 143 | Y / 334 | Y / 89 |
| q13 | anpp | - / 4536 | - / 108 | - / 38 | - / 8 |
| q14 | anpp | - / 4536 | - / 70 | - / 38 | Y / 3 |
| q15 | anpp | Y / 4536 | Y / 143 | Y / 38 | Y / 8 |
| q22 | pharmnet | - / 4536 | - / 143 | - / 12 | - / 2 |
| q23 | pharmnet | Y / 4536 | Y / 191 | - / 26 | - / 0 |
| q24 | anpp | - / 4536 | - / 143 | - / 12 | Y / 2 |
| q25 | anpp | Y / 4536 | Y / 70 | Y / 26 | Y / 2 |
| q26 | anpp | Y / 4536 | Y / 143 | Y / 26 | Y / 6 |
| q27 | anpp | - / 4536 | - / 108 | Y / 12 | Y / 2 |
| q28 | anpp | - / 4536 | - / 119 | Y / 12 | Y / 3 |
| q29 | anpp | - / 4536 | - / 104 | Y / 11 | Y / 2 |
| q30 | ansm | Y / 4536 | Y / 70 | Y / 4536 | Y / 70 |
| q31 | ansm | - / 4536 | - / 310 | - / 4536 | - / 310 |
| q32 | dailymed | - / 4536 | - / 194 | - / 11 | - / 0 |
| q33 | ministry | - / 4536 | - / 95 | Y / 334 | Y / 20 |

Remarks (facts from the table only):

- In "drug + scope", 8 of the 16 hits have a pool of 3 or fewer (q03, q08, q14, q24,
  q25, q27, q28, q29): guaranteed, not retrieval successes.
- q23 and q32 have an empty pool (0) in "drug + scope": the scope looks only in ANPP.
  q23 is a hit without scope and a miss with it for that reason.
- q13, q22, q31 and q32 are misses in every mode. The reason is not investigated:
  no explanation is claimed here.
- q27 is an English question on French passages and q32 a French question on an English
  label (cross-language cases). q24 and q25 are misspelled on purpose. Only q25 is a hit
  without scope; q24 needs both oracles. Not enough cases to conclude anything.

## How to rerun the comparison (BM25, embeddings, hybrid, detected)

Results of the embeddings and hybrid runs are in `docs/retrieval_embeddings.md`
(branch eval/retrieval-embeddings). One command, run by M3: the 5 vector files are only on
M3's machine, in `data/cache/`. Embeddings use PRECOMPUTED query vectors, so the questions
file must be the 33-line file. Set type of every row: development (n = 21 annotated questions).

Linux / macOS:

    git show eval/questions-q22-q33:eval/questions.jsonl > /tmp/questions_33.jsonl
    PYTHONPATH=src python scripts/compare_harness.py --questions /tmp/questions_33.jsonl --set-type development

PowerShell (NOT tested on Windows):

    git show eval/questions-q22-q33:eval/questions.jsonl | Out-File -Encoding utf8 questions_33.jsonl
    $env:PYTHONPATH = "src"
    python scripts/compare_harness.py --questions questions_33.jsonl --set-type development

BOM risk: in Windows PowerShell 5, `Out-File -Encoding utf8` writes a BOM, and the first JSON
line may then fail to parse. PowerShell 7 writes UTF-8 without a BOM. Check with
`Get-Content questions_33.jsonl -TotalCount 1`; if the first line fails to load, rewrite the
file without a BOM. `questions_33.jsonl` must stay out of Git.

## Not done yet

- Embeddings and hybrid: run, see `docs/retrieval_embeddings.md` (branch eval/retrieval-embeddings). The "not run" rows of the summary table above are not filled in this file; the held-out row is still missing.
- Unannotated questions (12) are not scored.