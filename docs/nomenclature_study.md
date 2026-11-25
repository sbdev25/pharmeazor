# Nomenclature file study (M2)

Date of the counts: 2026-11-24. Author: M2. Status: ready for review.

Purpose: describe the file as it is. No value is interpreted. Fields such as list_class, type and status are reported as printed.

## 1. File

- File: clean_NOMENCLATURE.VERSION.AOUT_.2026-.xlsx (data/raw/nomenclature/, not in Git).
- SHA-256 independently verified by M1 on 2026-11-24 on the copy received through the private folder: 950617AAF9FC1417BE4FD9624A7F880C6AA753D91CBFA8D903A9646969C65DEE
- The older file liste-des-medicaments-enrgistres-2025.xlsx is superseded and is not described here.

## 2. Sheets (counted by script on 2026-11-24)

| Sheet | Raw rows incl. header lines and blank rows (max_row) | Non-empty rows, header included | max_column | Parsed into configs/nomenclature.csv |
|---|---|---|---|---|
| Nomenclature Aout 2026 | 5441 | 5430 | 36 | yes |
| Non Renouvelés (the sheet name ends with a space) | 1503 | 1496 | 19 | no |
| Retraits | 2690 | 2684 | 21 | no |

Two gaps are not explained here: raw rows 5441 minus 5425 csv rows = 16, and non-empty rows 5430 (header included) minus 5425 csv rows = 5.

## 3. configs/nomenclature.csv (5425 rows)

All rows come from one sheet: Nomenclature Aout 2026 (5425).

The 23 columns of configs/nomenclature.csv are 19 columns read from the first sheet (8 required, 11 optional) plus 4 added by the parser (source_sheet_row, source_file, source_sha256, source_sheet). Source: src/pharmeazor/convert/nomenclature.py: the list EXPECTED (required), the dictionary OPTIONAL_RENAME (optional) and the four df[...] assignments for source_sheet_row, source_file, source_sha256 and source_sheet (added), as read on develop 620dabd. The first sheet has 36 columns in total (max_column); the parser keeps these 19. The 19 of the sheet "Non Renouvelés" (max_column) is a different number and is unrelated. The sheet header row was not compared with the names in EXPECTED character by character; the parser raises an error if a required column is missing.

type (4 distinct values): GE 4362; RE 958; BIO 58; empty 47.

list_class (7 distinct values, spellings as printed): LISTE I 3970; empty 807; LISTE II 618; STUPEFIANT 21; Liste I 7; Liste II 1; lISTE I 1.

status (2 distinct values): F 4027; I 1398.

## 4. Rules

- The meaning of type, list_class and status is not interpreted.
- Products in "Retraits" and "Non Renouvelés" are never shown as registered equivalents.
- Spelling variants of list_class are reported, not merged.