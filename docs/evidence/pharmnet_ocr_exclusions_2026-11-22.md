# Pharm'Net documents excluded from the current pilot (2026-11-22)

Checked by: M1 for the OCR exclusions. The out-of-scope files below were identified by M3
as documents removed from the previous Pharm'Net manifest because their drugs were outside
the 10-drug pilot scope.

## Summary

The exclusions are separated by reason. OCR quality exclusions must not be confused with
documents outside the pilot scope.

### A. OCR quality exclusions (2 files)

| File | Drug | Level | Pages | OCR confidence | Verdict |
|---|---|---:|---:|---|---|
| `pharmnet_paracetamol_doliprane-2-4.pdf` | paracétamol | 4 | 1 | not flagged (above 60); failed manual check | EXCLUDED, not ingested |
| `pharmnet_ramipril_triatec.pdf` | ramipril | 4 | 1 | 58.7 (threshold 60) | EXCLUDED, not ingested |

Source: Pharm'Net (pharmnet-dz.com), collected by hand on 2026-11-15. The URLs were in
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

Digit error rate on the dosing table: not computed; table structure destroyed (weight column
lost, values detached from rows, "6.25" read as "625"), so digits cannot be matched to rows.
See the failure list.

## 2. TRIATEC (ramipril)

- OCR confidence 58.7, below the 60 threshold.
- Text mostly garbled, with Arabic-script noise inside a French page (133 protected control
  characters kept by the cleaner).
- The dosing section is unreadable (fragments only), so no dose line is reliable.
- Digit error rate: not computable, dosing section unreadable.

### B. Out-of-scope documents (3 files)

These three files were removed from the previous Pharm'Net manifest by M3 because their
drug products were outside the 10-drug pilot scope. This is a scope exclusion, not an OCR
quality exclusion.

| File | Drug / product | Reason |
|---|---|---|
| `pharmnet_amoxicilline-acide-clavulanique_augmentin-enfant.pdf` | Amoxicilline + acide clavulanique (Augmentin enfant) | Combination product excluded from the 10-drug pilot scope |
| `pharmnet_losartan-potassique-hydrochlorothiazide_co-norta.pdf` | Losartan potassique + hydrochlorothiazide (Co-Norta) | Outside the 10-drug pilot scope |
| `pharmnet_spironolactone_aldactone.pdf` | Spironolactone (Aldactone) | Outside the 10-drug pilot scope |

Clarification concerning amoxicilline: configs/pilot_set.csv contains a pilot entry for amoxicilline as a single-ingredient drug. The excluded document is specifically the combination product amoxicilline + acide clavulanique (Augmentin enfant), which M3 decided to exclude from the current pilot. The presence of single-ingredient amoxicilline in the pilot does not mean that this combination product is included.
The Aldactone document filename is `pharmnet_spironolactone_aldactone.pdf`.

## Consequences

- The two OCR-excluded documents are not ingested. Coverage records paracétamol and ramipril
  as "Pharm'Net: found, excluded (OCR quality)". Ramipril keeps the ministry source only.
- The three out-of-scope files above were removed from the previous manifest because their drug products are outside the 10-drug pilot scope. The Augmentin exclusion applies specifically to the amoxicilline + acide clavulanique combination, not to single-ingredient amoxicilline. These documents are not classified as OCR failures
- Arabic OCR remains unverified on a real clean scan.
- Nothing is filled from memory. Missing values are "source absente".
