# Pharm'Net scans excluded for OCR quality (2026-11-22)

Checked by: M1.
Method: scratch ingestion (`ingest_manual` on a scratch database; nothing reached
`data/db/pharmeazor.sqlite`), then comparison of the OCR text with the PDF.
Rule applied: a document with a wrong digit in a dose line is excluded, never used.
Only short excerpts are quoted. Leaflet text is not republished.

## Summary

| File | Drug | Level | Pages | OCR confidence | Verdict |
|---|---|---|---|---|---|
| pharmnet_paracetamol_doliprane-2-4.pdf | paracétamol | 4 | 1 | not flagged (above 60); failed manual check | EXCLUDED, not ingested |
| pharmnet_ramipril_triatec.pdf | ramipril | 4 | 1 | 58.7 (threshold 60) | EXCLUDED, not ingested |

Source: Pharm'Net (pharmnet-dz.com), collected by hand on 2026-11-15. The URLs are in
`data/manual/manifest_pharmnet.csv` (git history, before this commit).

SHA-256 of the original PDFs (kept outside Git):
- DOLIPRANE: `d4cda2531692439eb63b16590d143f134c664929361f484c8d49547b20db6823`
- TRIATEC: `bbe7ac7fee506ddd91ffc5203d99cfc7cd054bb23a559bdb2fcb5f4381d50abd`

## 1. DOLIPRANE 2,4 % suspension

Failures found (OCR text compared with the PDF table):
- Weight column lost or corrupted: 6 of the 8 weight ranges are absent.
- Decimal point lost: "6.25 ml" read as "625" (a factor of 100).
- Units misread: "ml" read as "mi".
- Several doses and volumes missing or detached from their row (150, 180, 240 and 300 mg;
  10, 12.5 and 15 ml). The row structure is destroyed, so no number can be tied to a weight.
- Title read as "Dobliprane"; one block of text duplicated.

Source defects (not OCR errors):
- The table is cut off in the PDF: the last row (26-40 kg) mentioned in the prose is not
  visible on the page. It is not reconstructed.
- The prose gives daily maxima (1500 mg for 21-25 kg, 2000 mg for 26-40 kg) that do not
  line up with the visible table (1200 mg for 21-24 kg, 1440 mg for 25-32 kg). Recorded as
  written, not resolved. This is inside one document, so it does not count toward the 10
  disagreements between sources.

Digit error rate on the dosing table: **Digit error rate on the dosing table: not computed; table structure destroyed (weight column lost, values detached from rows, "6.25" read as "625"), so digits cannot be matched to rows. See the failure list.**.

## 2. TRIATEC (ramipril)

- OCR confidence 58.7, below the 60 threshold.
- Text mostly garbled, with Arabic-script noise inside a French page (133 protected control
  characters kept by the cleaner).
- The dosing section is unreadable (fragments only), so no dose line is reliable.
- Digit error rate: not computable, dosing section unreadable.

## Consequences

- Neither document is ingested. The Pharm'Net manifest keeps only BIOPAMOX (text PDF,
  32 pages, already ingested).
- Coverage table: paracétamol and ramipril show "Pharm'Net: found, excluded (OCR quality)".
  Ramipril keeps the ministry source only.
- Arabic OCR remains unverified on a real clean scan.
- Nothing is filled from memory. Missing values are "source absente".