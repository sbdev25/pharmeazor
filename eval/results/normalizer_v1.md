# Normalizer results

- Run date: 2026-11-22
- Dataset status: development set (no held-out test set).
- Command: `python scripts/eval_normalizer.py`
- Prerequisite: run `python scripts/build_dictionary.py` first; eval_normalizer.py reads configs/drug_dictionary.csv, which is regenerated.
- Matcher: cutoff 85, margin 5; rules: exact text, longer forms (`salt_or_longer_form`), equal digits (`digit_mismatch`), fuzzy.
- Dictionary: configs/drug_dictionary.csv, 5425 rows; nomenclature Nomenclature Aout 2026, source sha256 (first 12) 950617aaf9fc.
- Variants: eval/name_variants.csv, 91 rows (55 pilot rows), sha256 fd6b5b5f41575a7c1c99744a12bba3f5c83e89b766c27a170d9803f7728cab85.
- Previous run: 81 / 91 correct, 0 silent errors (reported, not re-run; matcher before the longer-form and digit rules).

## Legend

- **correct**: the matcher gave the expected outcome. Exact DCI, exact brand, case/accent
  and typo variants: status `match` where the expected DCI is among the matched DCIs.
  Ambiguous variants
  (`is_ambiguous = 1`): status `ambiguous`, meaning the matcher flagged the name instead of
  guessing. `not_found` variants: status `not_found`.
- **flagged**: the matcher did not return a certain match and did not give the expected
  outcome (for example `ambiguous` or `not_found` where a match was expected, or
  `not_found` where `ambiguous` was expected). A safe miss: nobody is misled.
- **silent_errors**: status `match` where the expected DCI is not among the matched DCIs, or
  `match` where `ambiguous` or
  `not_found` was expected. A wrong result presented as certain. This is the number that
  matters in a drug-safety setting.
- On every row: n = correct + flagged + silent_errors. accuracy = correct / n.

## How eval/name_variants.csv was built

- Written by M3: 91 rows (55 on pilot drugs). The expected DCI of each row comes from
  configs/nomenclature.csv (the ministry sheet), never from memory.
- Checked against the 2026-08 nomenclature table: 1060 source rows examined, 0 mismatches.

## All variants (91 rows)

| type         |   n |   correct |   flagged |   silent_errors |   accuracy |
|:-------------|----:|----------:|----------:|----------------:|-----------:|
| ambiguous    |   6 |         3 |         3 |               0 |      0.5   |
| brand_exact  |  26 |        25 |         1 |               0 |      0.962 |
| case_accent  |  10 |         9 |         1 |               0 |      0.9   |
| dci_exact    |  26 |        26 |         0 |               0 |      1     |
| not_found    |   3 |         3 |         0 |               0 |      1     |
| typo_accent  |   5 |         4 |         1 |               0 |      0.8   |
| typo_double  |   5 |         5 |         0 |               0 |      1     |
| typo_missing |   5 |         4 |         1 |               0 |      0.8   |
| typo_swap    |   5 |         3 |         2 |               0 |      0.6   |
| TOTAL        |  91 |        82 |         9 |               0 |      0.901 |

## Pilot rows only (55 rows, in_pilot = 1)

| type         |   n |   correct |   flagged |   silent_errors |   accuracy |
|:-------------|----:|----------:|----------:|----------------:|-----------:|
| brand_exact  |  10 |         9 |         1 |               0 |      0.9   |
| case_accent  |  10 |         9 |         1 |               0 |      0.9   |
| dci_exact    |  15 |        15 |         0 |               0 |      1     |
| typo_accent  |   5 |         4 |         1 |               0 |      0.8   |
| typo_double  |   5 |         5 |         0 |               0 |      1     |
| typo_missing |   5 |         4 |         1 |               0 |      0.8   |
| typo_swap    |   5 |         3 |         2 |               0 |      0.6   |
| TOTAL        |  55 |        49 |         6 |               0 |      0.891 |

## Ambiguous variants not handled as expected (3)

| query       | expected   | got       | reason                                    | note                                                                                                            |
|:------------|:-----------|:----------|:------------------------------------------|:----------------------------------------------------------------------------------------------------------------|
| MUTI BIC    | ambiguous  | not_found | no dictionary text above the fuzzy cutoff | shared beginning of near-identical brands (ratio 96.2); brands: 2, DCI strings: 2; must be flagged, not guessed |
| GENTA       | ambiguous  | not_found | no dictionary text above the fuzzy cutoff | shared beginning of near-identical brands (ratio 94.1); brands: 4, DCI strings: 3; must be flagged, not guessed |
| RELIPOIETIN | ambiguous  | not_found | no dictionary text above the fuzzy cutoff | shared beginning of near-identical brands (ratio 93.8); brands: 3, DCI strings: 2; must be flagged, not guessed |
