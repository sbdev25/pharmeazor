# Nomenclature file study (M2)

Date of the counts: 2026-11-24. Author: M2. Status: ready for review.

Purpose: describe the file as it is. No value is interpreted. Fields such as list_class, type and status are reported as printed.

## 1. File

- File: clean_NOMENCLATURE.VERSION.AOUT_.2026-.xlsx (data/raw/nomenclature/, not in Git).
- SHA-256 (confirmed by M1): 950617AAF9FC1417BE4FD9624A7F880C6AA753D91CBFA8D903A9646969C65DEE
- The older file liste-des-medicaments-enrgistres-2025.xlsx is superseded and is not described here.

## 2. Sheets (counted by script on 2026-11-24)

| Sheet | Raw rows incl. header lines and blank rows (max_row) | Non-empty rows, header included | max_column | Parsed into configs/nomenclature.csv |
|---|---|---|---|---|
| Nomenclature Aout 2026 | 5441 | 5430 | 36 | yes |
| Non Renouvelés (the sheet name ends with a space) | 1503 | 1496 | 19 | no |
| Retraits | 2690 | 2684 | 21 | no |

The difference between 5430 non-empty rows and 5425 csv rows is not explained here.

## 3. configs/nomenclature.csv (5425 rows)

All rows come from one sheet: Nomenclature Aout 2026 (5425).

type (4 distinct values): GE 4362; RE 958; BIO 58; empty 47.

list_class (7 distinct values, spellings as printed): LISTE I 3970; empty 807; LISTE II 618; STUPEFIANT 21; Liste I 7; Liste II 1; lISTE I 1.

status (2 distinct values): F 4027; I 1398.

## 4. Rules

- The meaning of type, list_class and status is not interpreted.
- Products in "Retraits" and "Non Renouvelés" are never shown as registered equivalents.
- Spelling variants of list_class are reported, not merged.