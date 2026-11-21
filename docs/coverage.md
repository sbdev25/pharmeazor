# Coverage: pilot drugs x sources

Generated 2026-11-21 by scripts/build_coverage.py from the manifests, the optional database and configs/coverage_manual.csv.
Nomenclature: Nomenclature Aout 2026, sha256 950617aaf9fc, 5425 rows.
Manifests: 15 rows (anpp 10, pharmnet 5); on HOLD: 4; not on HOLD: 11. Database: not checked.

| Drug | ANPP | Nomenclature | ANSM Thésaurus | DailyMed/EMA | Pharm'Net | MEDAlgérie | dzair-pharma |
|---|---|---|---|---|---|---|---|
| paracétamol | found (2); ingested: pending | literal match (89); ingested: no | table not delivered; ingested: no | not checked; ingested: no | found (1); ingested: no | not checked; ingested: no | not checked; ingested: no |
| ibuprofène | found (1); ingested: pending | literal match (55); ingested: no | table not delivered; ingested: no | not checked; ingested: no | none found by hand; ingested: no | not checked; ingested: no | not checked; ingested: no |
| acide acétylsalicylique | found (1); ingested: pending | literal match (8); ingested: no | table not delivered; ingested: no | not checked; ingested: no | none found by hand; ingested: no | not checked; ingested: no | not checked; ingested: no |
| clarithromycine | none found by hand; ingested: no | literal match (21); ingested: no | table not delivered; ingested: no | not checked; ingested: no | none found by hand; ingested: no | not checked; ingested: no | not checked; ingested: no |
| métronidazole | found (2); ingested: pending | literal match (30); ingested: no | table not delivered; ingested: no | not checked; ingested: no | none found by hand; ingested: no | not checked; ingested: no | not checked; ingested: no |
| amoxicilline | none found by hand; ingested: no | longer forms only (to verify); ingested: no | table not delivered; ingested: no | not checked; ingested: no | found (1); ingested: pending | not checked; ingested: no | not checked; ingested: no |
| ramipril | none found by hand; ingested: no | literal match (20); ingested: no | table not delivered; ingested: no | not checked; ingested: no | found (1); ingested: no | not checked; ingested: no | not checked; ingested: no |
| valsartan | combinations only; ingested: no | literal match (34); ingested: no | table not delivered; ingested: no | not checked; ingested: no | none found by hand; ingested: no | not checked; ingested: no | not checked; ingested: no |
| bisoprolol | found (2); ingested: pending | longer forms only (to verify); ingested: no | table not delivered; ingested: no | not checked; ingested: no | none found by hand; ingested: no | not checked; ingested: no | not checked; ingested: no |
| amlodipine | found (2); ingested: pending | longer forms only (to verify); ingested: no | table not delivered; ingested: no | not checked; ingested: no | none found by hand; ingested: no | not checked; ingested: no | not checked; ingested: no |

Legend:
- found: collected by hand (a manifest row), or a manual fact with who and when. "none found by hand" is not evidence of absence.
- ingested: yes = confirmed in the database; no = not in the database or on HOLD or nothing collected; pending = in a manifest without HOLD, not confirmed.
- Nomenclature "literal match" means the DCI is written exactly like the drug in the sheet; it does not mean "currently marketed" (the Retraits and Non Renouvelés sheets are not parsed). The nomenclature and the ANSM table are not ingested.
- Details per drug and source: docs/coverage.csv.
