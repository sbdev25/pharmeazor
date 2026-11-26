# Pharm'Net documents excluded from the current pilot (2026-11-22)

## Summary

The exclusions are separated by reason: OCR quality exclusions and documents outside the 10-drug pilot scope.

The documents are recorded in two different sets:
- **2026-11-15 set:** the DOLIPRANE and TRIATEC documents.
- **2026-11-22 set:** the AUGMENTIN enfant, Co-Norta, and Aldactone documents.

These are two distinct sets and must not be treated as one collection batch.

### A. OCR quality exclusions (3 files)

| File | Drug / product | Reason | Set date | Verdict |
|---|---|---|---|---|
| `pharmnet_paracetamol_doliprane-2-4.pdf` | paracétamol (DOLIPRANE) | OCR quality: dosing table structure destroyed; values cannot be matched reliably to weight ranges | 2026-11-15 | EXCLUDED, not ingested |
| `pharmnet_ramipril_triatec.pdf` | ramipril (TRIATEC) | OCR quality: confidence 58.7, below the threshold of 60; dosing section unreadable | 2026-11-15 | EXCLUDED, not ingested |
| `pharmnet_amoxicilline-acide-clavulanique_augmentin-enfant.pdf` | amoxicilline + acide clavulanique (AUGMENTIN enfant) | Scanned notice, poor OCR quality | 2026-11-22 | EXCLUDED, not ingested |

The 2026-11-15 documents were collected by hand from Pharm'Net (pharmnet-dz.com). Their URLs were recorded in `data/manual/manifest_pharmnet.csv` (Git history, before this commit).

SHA-256 of the original PDFs from the 2026-11-15 set (kept outside Git):
- DOLIPRANE: `d4cda2531692439eb63b16590d143f134c664929361f484c8d49547b20db6823`
- TRIATEC: `bbe7ac7fee506ddd91ffc5203d99cfc7cd054bb23a559bdb2fcb5f4381d50abd`

## 1. DOLIPRANE 2,4 % suspension

Failures found (OCR text compared with the PDF table):
- Weight column lost or corrupted: 6 of the 8 weight ranges are absent.
- Decimal point lost: "6.25 ml" read as "625" (a factor of 100).
- Units misread: "ml" read as "mi".
- Several doses and volumes missing or detached from their row (150, 180, 240 and 300 mg; 10, 12.5 and 15 ml). The row structure is destroyed, so no number can be tied to a weight.
- Title read as "Dobliprane"; one block of text duplicated.

Source defects (not OCR errors):
- The table is cut off in the PDF: the last row (26-40 kg) mentioned in the prose is not visible on the page. It is not reconstructed.
- The prose gives daily maxima (1500 mg for 21-25 kg, 2000 mg for 26-40 kg) that do not line up with the visible table (1200 mg for 21-24 kg, 1440 mg for 25-32 kg). Recorded as written, not resolved. This is inside one document, so it does not count toward the 10 disagreements between sources.

Digit error rate on the dosing table: not computed; table structure destroyed (weight column lost, values detached from rows, "6.25" read as "625"), so digits cannot be matched to rows. See the failure list.

## 2. TRIATEC (ramipril)

- OCR confidence 58.7, below the 60 threshold.
- Text mostly garbled, with Arabic-script noise inside a French page (133 protected control characters kept by the cleaner).
- The dosing section is unreadable (fragments only), so no dose line is reliable.
- Digit error rate: not computable, dosing section unreadable.

## 3. AUGMENTIN enfant (amoxicilline + acide clavulanique)

- Scanned notice, poor OCR quality.
- Excluded from ingestion because of OCR quality.
- No OCR confidence score or detailed OCR error measurements are reported here.

### B. Out-of-scope documents (2 files)

These two files belong to the 2026-11-22 set. They are out of scope because their drug products are outside the 10-drug pilot scope.

| File | Drug / product | Reason | Set date |
|---|---|---|---|
| `pharmnet_losartan-potassique-hydrochlorothiazide_co-norta.pdf` | Losartan potassique + hydrochlorothiazide (Co-Norta) | Outside the 10-drug pilot scope | 2026-11-22 |
| `pharmnet_spironolactone_aldactone.pdf` | Spironolactone (Aldactone) | Outside the 10-drug pilot scope | 2026-11-22 |

Clarification concerning amoxicilline: `configs/pilot_set.csv` contains a pilot entry for amoxicilline as a single-ingredient drug. The AUGMENTIN enfant document concerns the combination amoxicilline + acide clavulanique. It is excluded from ingestion because it is a scanned notice with poor OCR quality, not because single-ingredient amoxicilline is outside the pilot.

The Aldactone document filename is `pharmnet_spironolactone_aldactone.pdf`.

## Consequences

- The three OCR-excluded documents are not ingested.
- Coverage records paracétamol and ramipril as "Pharm'Net: found, excluded (OCR quality)".
- The AUGMENTIN enfant document is also excluded for OCR quality. Its exclusion applies to this scanned notice and does not remove single-ingredient amoxicilline from the pilot.
- The two out-of-scope documents, Co-Norta and Aldactone, are not included in the current 10-drug pilot.
- Arabic OCR remains unverified on a real clean scan.
- Nothing is filled from memory. Missing values are "source absente".

**HOLD vs exclusion rule:** The BIOCLAV RCP is marked `HOLD (combination convention not merged)` because the combination convention has not been merged. The 2026-11-22 DOLIPRANE scan is marked `HOLD (scan, digit check not done)` pending digit verification. These are manifest HOLD states and must not be confused with OCR quality exclusions documented above. The 2026-11-15 DOLIPRANE and TRIATEC documents, and the AUGMENTIN enfant scan, are documented separately as excluded from ingestion because of OCR quality.

## Excluded page list

The exclusions below are at document level. Every page belonging to each excluded PDF was excluded from ingestion.

| Document | Excluded pages | Page count | Basis |
|---|---:|---:|---|
| DOLIPRANE 2-4 | 1 | 1 | Dosing table structure destroyed; values cannot be matched reliably to weight ranges |
| TRIATEC (ramipril) | 1 | 1 | OCR confidence 58.7, below threshold 60; dosing section unreadable |
| AUGMENTIN enfant | 1-2 | 2 | Scanned notice with poor OCR quality; document excluded as a whole |

Page counts were checked directly from the original PDFs using PyMuPDF on 2026-11-26.

Important: this is a list of pages excluded because their entire source documents were excluded. It does not claim that each page received an independent OCR error-rate measurement.
