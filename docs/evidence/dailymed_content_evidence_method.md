# DailyMed content evidence: method note

Date: 2026-12-09
Author: M2

## What this is
`dailymed_content_evidence.csv` is a byte-for-byte copy of `data/manual/manifest_dailymed_verified.csv` as found on `origin/develop` (7792d91). It documents all 14 rows. No row is excluded. The 11 manifest columns are kept unchanged (file_path, drug, source, source_url, collected_at, language, authority_level, format, source_version, doc_type, notes). No content column was added: the ingested texts (`data/text/`) are not available on the author's machine, and nothing was written from memory.

SHA-256 of both files (identical): DB13420D9DA1A0A0C978F99D0DD9DC49CAF4A0AB060AC56ED3DFC86F123F80BF

## Method (join by SHA-256)
For each of the 14 rows, the local PDF named in `file_path` was read, its SHA-256 computed and compared with the `sha256` value written in the `notes` column.
Result: 14 of 14 files exist locally and 14 of 14 computed hashes equal the hash in `notes`.

Scope of this check: it shows that the author's local copy of each file matches the manifest. It does not show that the local copy equals the copy ingested on M1's machine, and it says nothing about the content (product form, sections present).

## Comparison with fix/dailymed-provenance
`git diff origin/develop origin/fix/dailymed-provenance -- data/manual/manifest_dailymed_verified.csv` printed nothing: the manifest file is identical on both branches. No row of this file differs because of commit 35c4596. Any effect of 35c4596 on other files (database, ingested texts) was not examined.

## Possible duplicate labels
No two rows share the same setid in the source_url. Several drugs have two rows (acide acétylsalicylique, clarithromycine, valsartan, bisoprolol), each with a different setid, a different labeler and a different SHA-256. They are not treated as duplicates. Same-text duplication was not checked (texts not available).

## Known limits
- Ramipril (setid 055bb582...): the file downloaded from the URL on 2026-11-29 differs from the ingested file (different SHA-256, page count and labeler line). The cause is not established. The ingested file is identified by its SHA-256 (7fd45289...).
- Paracétamol: the file name says CVS-PHARMACY but the printed labeler is Unit Dose Solutions, Inc.; this is recorded in the notes column.
- Métronidazole: several labeler names are printed in the file and are not interpreted.

## Personal data check
None found in the 14 rows (public leaflet metadata only).