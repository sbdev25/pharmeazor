# ANSM records with missing interaction level

Date checked: 2026-11-26
Source: ANSM Thesaurus, version 15 September 2023
Source page: 19 (zero-based `source_page`)

## Decision

KEEP both records in the extracted dataset.
FLAG both records as having a missing interaction level.
NEVER infer, guess, or fill the missing level.

The source does not provide a level for these two records.
Both `level_raw` and `level` must remain empty.

## Records

| Drug A | Drug B | source_page | level_raw | level |
|---|---|---:|---|---|
| ANTICHOLINESTÉRASIQUES | MEDICAMENTS ATROPINIQUES | 19 | empty | empty |
| ANTICHOLINESTÉRASIQUES | AUTRES MEDICAMENTS ANTICHOLINESTERASIQUES | 19 | empty | empty |

## Evidence

- CLI run: `ansm_run_2026-11-26.txt`
- Output CSV: `C:\dev\pharmeazor-scratch\interactions_ansm_rerun_2026-11-26.csv`
- The CLI reports exactly 2 missing-level records on source page 19.
- Both records were checked in the output CSV; their level fields remain empty.

No production data or parser code was changed for this decision.
