# Coverage table: pilot drugs x sources

Generated 2026-11-24 by scripts/build_coverage_table.py from the database (22 documents), configs/coverage_facts.csv and the ANSM CSV.

| Drug | anpp | ministry | pharmnet | ansm | dailymed | ema |
|---|---|---|---|---|---|---|
| paracétamol | ingested (2) | ingested (1; plain DCI) | found; excluded (OCR) | ingested; interactions only; 2 distinct pairs under this name | found by hand; not ingested (on hold) | source absente (no document recorded) |
| ibuprofène | ingested (1) | ingested (1; plain DCI) | source absente (no document recorded) | no entry under this name (not 'no interaction'; not counted as a source) | found by hand; not ingested (on hold) | present in EMA search (Vlustozik; Pedea; INN ibuprofen; Authorised); IV; premature newborns; patent ductus arteriosus |
| acide acétylsalicylique | ingested (1) | ingested (1; plain DCI) | source absente (no document recorded) | ingested; interactions only; 17 distinct pairs under this name | found by hand; not ingested (on hold) | source absente (no document recorded) |
| clarithromycine | not found by hand | ingested (1; plain DCI) | source absente (no document recorded) | ingested; interactions only; 17 distinct pairs under this name | found by hand; not ingested (on hold; file-to-URL links unverified) | source absente (no document recorded) |
| métronidazole | ingested (2) | ingested (1; plain DCI) | source absente (no document recorded) | ingested; interactions only; 6 distinct pairs under this name | found by hand; not ingested (on hold) | source absente (no document recorded) |
| amoxicilline | not found by hand | ingested (1; salt form) | ingested (1) | no entry under this name (not 'no interaction'; not counted as a source) | found by hand; not ingested (on hold) | source absente (no document recorded) |
| ramipril | not found by hand | ingested (1; plain DCI) | found; excluded (OCR) | no entry under this name (not 'no interaction'; not counted as a source) | found by hand; not ingested (on hold) | source absente (no document recorded) |
| valsartan | no plain document (combinations only; not ingested) | ingested (1; plain DCI) | source absente (no document recorded) | no entry under this name (not 'no interaction'; not counted as a source) | found by hand; not ingested (on hold) | source absente (no document recorded) |
| bisoprolol | ingested (2) | ingested (1; salt form) | source absente (no document recorded) | no entry under this name (not 'no interaction'; not counted as a source) | found by hand; not ingested (on hold) | source absente (no document recorded) |
| amlodipine | ingested (2) | ingested (1; salt form) | source absente (no document recorded) | ingested; interactions only; 1 distinct pairs under this name | found by hand; not ingested (on hold) | source absente (no document recorded) |

Legend: ingested = in the database; found; not ingested = collected by hand, not in
the database; source absente = nothing recorded. ANSM covers interactions only and
the pair count is a name match, not class membership. Never filled from memory.
