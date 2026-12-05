# Retrieval results: BM25 baseline (development) and held-out run (last section)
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

- Embeddings and hybrid: run, see `docs/retrieval_embeddings.md` (branch eval/retrieval-embeddings). The "not run" rows of the summary table above are not filled in this file; the held-out run (2026-12-05) is in the last section
- Unannotated questions (12) are not scored.


## Held-out run (v3), 2026-12-05

**Set type: held-out, written by M3 / Claude, not independent.** Run once, nothing changed after seeing the results.

- Questions: `eval/heldout_questions_v2_annotated.jsonl` (20 questions, q44-q63, 10 pilot drugs, SHA-256 `ca8bb84616ac1ae1eb2e1e26dd4f1ba2f8c37fed16ff0bb98de150afc2bbdf4b`). Written from the drug list without reading passages; 9 of the 20 were replaced at the annotator's request and written after the batch-1 annotation outcome was known (bias toward documented topics).
- Scored: **n = 12** annotated questions. Not scored: q48 (no annotation, no decision), 5 "source absente" (q50, q51, q55, q60, q63), 2 refusals (q61, q62). The 5 absent questions and the refusals are meant for the answer chain, not for Hit@3.
- Pool: `data/cache/passages.jsonl`, 4,536 passages, SHA-256 `d1a3367b08c950bb19cc9ee4d3aa0363ce698f2f7e4d9d04f5627e40e0499878`. None of the 12 reference passages is among the 106 truncated passages (checked by script).
- Embeddings: `intfloat/multilingual-e5-small`, revision `614241f622f53c4eeff9890bdc4f31cfecc418b3`, precomputed query vectors (SHA-256 `30cbbfd0ba9535212eb79143c195a89924164c0ec4f27026d581bd6c6d1d2ae4`). Query encoding on Colab with sentence-transformers 5.7.0, torch 2.14.1+cpu, transformers 5.24.0 (the passage vectors were built with 5.22.1; effect not tested). Hybrid: RRF, constants untuned.
- Code: branch `eval/heldout-v3-replacement` (tip d385ae5); `src/pharmeazor/retrieve` and `src/pharmeazor/normalize` are identical to the freeze commit 60f4b49.
- Command: `PYTHONPATH=src python3 scripts/compare_harness.py --questions eval/heldout_questions_v2_annotated.jsonl --set-type "held-out, written by M3 / Claude, not independent" --query-tag multilingual-e5-small_heldout_v3_2026-12-05 --per-question`. Raw output kept outside Git (SHA-256 `0a7a5c4fd17d7e7baef6b1d6590d1b4a28aa61ee6c4e085f173c615b1a0d87c7`).

### Summary (n = 12)

| Mode | Type | BM25 top-1 / top-3 | e5-small top-1 / top-3 | Hybrid top-1 / top-3 |
|---|---|---|---|---|
| no filter | realistic | 1 / 2 of 12 | 2 / 2 of 12 | 2 / 4 of 12 |
| **detected** | realistic | 0 / 3 of 12 | 1 / 2 of 12 | 1 / 3 of 12 |
| oracle_drug | oracle-assisted | 2 / 4 of 12 | 2 / 2 of 12 | 2 / 4 of 12 |
| oracle_category | oracle-assisted | 2 / 4 of 12 | 2 / 4 of 12 | 2 / 4 of 12 |
| oracle_both | oracle-assisted | 2 / 5 of 12 | 3 / 4 of 12 | 2 / 5 of 12 |

In "detected", the drug filter was not applied on 6 of 12 questions (same for the three retrievers). "detected" is the realistic row; oracle rows take drug and category from the annotation.

### Per question, top-3 (Y = hit, - = miss)

| Question | BM25 no filter | e5 no filter | Hybrid no filter | BM25 detected | e5 detected | Hybrid detected |
|---|---|---|---|---|---|---|
| q44 | - | - | Y | Y | - | Y |
| q45 | - | - | - | - | - | - |
| q46 | - | - | - | - | - | - |
| q47 | - | - | - | - | - | - |
| q49 | Y | Y | Y | - | - | - |
| q52 | - | - | - | Y | Y | Y |
| q53 | - | - | - | - | - | - |
| q54 | Y | Y | Y | Y | Y | Y |
| q56 | - | - | - | - | - | - |
| q57 | - | - | - | - | - | - |
| q58 | - | - | - | - | - | - |
| q59 | - | - | Y | - | - | - |

Facts from the table and the raw output only:

- Six questions (q45, q46, q47, q53, q57, q58) are misses in all 15 retriever/mode rows. The reason was not investigated: no explanation is claimed.
- q49 is a hit without filter for the three retrievers and a miss with "detected" for all three. q52 is the opposite. q54 is a hit in all six columns shown.
- The three misspelled or brand-name questions (q45, q46, q47) are misses in every row; q57 is a mixed French/English question, also missed everywhere. Four cases: nothing can be concluded.

### Limits (read first)

- n = 12 and a single reference passage per question. A difference of one or two questions between methods shows nothing; no method is claimed to be better. "Does not hurt on this sample" is all the data supports.
- A miss can be a valid answer from another passage: 8 of the 12 annotations are "autre produit, meme substance" (another product with the same substance). The q49 reference is a CYP3A4 inhibitor example, not a dedicated pair. The size of this effect was not measured.
- Pool sizes were not printed in this run, so hits guaranteed by a small pool cannot be separated here (the development tables above do separate them).
- The development set (n = 21, query_names rules written after reading those questions) gave "detected" top-3 of 13 (BM25), 17 (embeddings), 14 (hybrid) of 21 (`docs/retrieval_embeddings.md`). The two sets differ in questions and size: the figures are not comparable, and the cause of the gap was not studied. The v3 set was meant to be at least as easy (9 questions written after the batch-1 outcome), so the low held-out figures are not explained by difficulty alone.
- Real-time query encoding is untested; the 5 "source absente" questions and the refusals are not evaluated here.