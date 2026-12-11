# ANPP content evidence: method note

Date: 2026-12-09
Author: M2

## What this is
`anpp_content_evidence.csv` lists the 10 ANPP RCPs that are ingested (those in `data/manual/manifest_anpp.csv`). For each file: SHA-256 and page count (computed by script from the local PDF), and the product name, pharmaceutical form and strength as printed in sections 1, 2 and 3 of the RCP.

Columns: file, doc_sha256, pages, product_as_printed, form_as_printed, strength_as_printed, read_by.

## How each value was obtained (column read_by)
- 5 rows: text of section 1 extracted by script from the PDF text layer and copied as printed (ASPIRINE Cardio, FLAGYL, BIODAZOLE, DETENSIEL, CARDENSIEL). The strength for these rows was taken from the same printed denomination line.
- 5 rows: read by eye on page 1 of the PDF by M2 (GELFEN, DOLIPRANE, PANADOL, MIBRAL 5 mg, MIBRAL 10 mg), because the script did not find section 1.

## Main finding
Ibuprofène: the only ingested ANPP document (GELFEN 5 %) is a topical gel (sections 1.1 and 3 print "Gel"). It does not support an oral ibuprofen dose question.

## Checks
All 10 SHA-256 equal the hash recorded in the notes column of `manifest_anpp.csv`. Page counts equal the manifest where the manifest states them (seen for DOLIPRANE 9 and PANADOL 7).

## Limits
- Covers ANPP only: 10 of the 37 documents. DailyMed (14) is in `dailymed_content_evidence.csv`. Ministry (10), ANSM (1) and Pharm'Net (2) are not done: they need `data/text/` on M1's machine.
- Sections present were not measured: a heading-string scan returned True for every file and does not discriminate.
- 7 other ANPP PDFs exist locally (BISPIRADENT, SPIRADENT, PANADOL EXTRA, RYNZA, XAMADOL, EXFORGE, MIBRAVAL). They are not in the manifest and not ingested (combinations, HOLD). They are not counted.
- Product names are copied as printed; no interpretation, no drug facts added.
- The MIBRAL 10 mg text pasted for reading stopped at the title of section 4.2: its posology was not read.

## Personal data check
None (public RCP metadata only).