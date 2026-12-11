# Coverage table: pilot drugs x sources

Generated 2026-12-05 by scripts/build_coverage_table.py from the database (37 documents), configs/coverage_facts.csv and the ANSM CSV.

| Drug | anpp | ministry | pharmnet | ansm | dailymed | ema |
|---|---|---|---|---|---|---|
| paracétamol | ingested (2) | ingested (1; plain DCI) | ingested (1) | ingested; interactions only; 2 distinct pairs under this name | ingested (1) | not searched (no record) |
| ibuprofène | ingested (1) | ingested (1; plain DCI) | found; not ingested (HOLD: proof sheets BUTAFEN 200 mg and 600 mg; not final leaflets) | no entry under this name (not 'no interaction'; not counted as a source) | ingested (1) | present in EMA search (Vlustozik; Pedea; INN ibuprofen; Authorised); IV; premature newborns; patent ductus arteriosus |
| acide acétylsalicylique | ingested (1) | ingested (1; plain DCI) | not searched (no record) | ingested; interactions only; 17 distinct pairs under this name | ingested (2) | not searched (no record) |
| clarithromycine | not found by hand | ingested (1; plain DCI) | not searched (no record) | ingested; interactions only; 17 distinct pairs under this name | ingested (2) | not searched (no record) |
| métronidazole | ingested (2) | ingested (1; plain DCI) | not searched (no record) | ingested; interactions only; 6 distinct pairs under this name | ingested (1) | not searched (no record) |
| amoxicilline | not found by hand | ingested (1; salt form) | ingested (1) | no entry under this name (not 'no interaction'; not counted as a source) | ingested (1) | not searched (no record) |
| ramipril | not found by hand | ingested (1; plain DCI) | found; excluded (OCR) | no entry under this name (not 'no interaction'; not counted as a source) | ingested (1) | not searched (no record) |
| valsartan | no plain document (combinations only; not ingested) | ingested (1; plain DCI) | not searched (no record) | no entry under this name (not 'no interaction'; not counted as a source) | ingested (2) | combination only (amlodipine + valsartan); not ingested (HOLD) |
| bisoprolol | ingested (2) | ingested (1; salt form) | not searched (no record) | no entry under this name (not 'no interaction'; not counted as a source) | ingested (2) | not searched (no record) |
| amlodipine | ingested (2) | ingested (1; salt form) | not searched (no record) | ingested; interactions only; 1 distinct pair under this name | ingested (1) | combination only (amlodipine + valsartan); not ingested (HOLD) |

Legend: ingested = in the database; found; not ingested = collected by hand, not in
the database; not searched = no search note, no manifest row. ANSM covers
interactions only and
the pair count is a name match, not class membership. Never filled from memory.
