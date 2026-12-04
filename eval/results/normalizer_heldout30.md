# Normalizer on M2's sealed 30 held-out variants

- Run date: 2026-12-03 (run once, nothing tuned after)
- Command: `python scripts/eval_normalizer_heldout.py`
- Variants: eval/heldout_variants_m2.csv, 30 rows, sha256 97db4f0f67a4a85283aeef30609c97ba6bca82ee903c5bee80ce21d185150f6e. File kept local, not in Git.
- Set type: held-out (written by M2; 18 random rows passed through an AI tool; not fully independent). n scored = 27, n unscored = 3 (empty expected_dci).
- Rule: resolve = status match and expected DCI in matched DCIs; flag = status ambiguous.
- Reported apart from the 91 development variants (accuracy 0.901).

## Scored rows

| type     |   n |   correct |   flagged |   silent_errors |   accuracy |
|:---------|----:|----------:|----------:|----------------:|-----------:|
| brand    |   9 |         9 |         0 |               0 |      1     |
| dci_form |   6 |         0 |         0 |               6 |      0     |
| other    |   3 |         2 |         1 |               0 |      0.667 |
| typo     |   9 |         3 |         0 |               6 |      0.333 |
| TOTAL    |  27 |        14 |         1 |              12 |      0.519 |

## Every row

| variant                                            | type     | wanted   | expected_dci            | got                        | matched                                                | outcome       |
|:---------------------------------------------------|:---------|:---------|:------------------------|:---------------------------|:-------------------------------------------------------|:--------------|
| PANADOL 1G                                         | brand    | resolve  | parac├®tamol             | match (exact)              | PARACETAMOL                                            | correct       |
| AZITHROMYCINE BEKER                                | brand    | resolve  | (empty)                 | match (exact)              | AZITHROMYCINE DIHYDRATEE EXPRIMEE EN AZITHROMYCINE     | unscored      |
| CLARIDAR 125                                       | brand    | resolve  | clarithromycine         | match (exact)              | CLARITHROMYCINE                                        | correct       |
| IBUFEN                                             | brand    | resolve  | ibuprof├¿ne              | match (exact)              | IBUPROFENE                                             | correct       |
| MIGRAMOL                                           | brand    | resolve  | parac├®tamol             | match (exact)              | PARACETAMOL                                            | correct       |
| METRONIDQZAZOLE MM                                 | brand    | resolve  | m├®tronidazole           | match (exact)              | METRONIDAZOLE                                          | correct       |
| RITOCINE                                           | brand    | resolve  | clarithromycine         | match (exact)              | CLARITHROMYCINE                                        | correct       |
| HUBIFEN                                            | brand    | resolve  | ibuprof├¿ne              | match (exact)              | IBUPROFENE                                             | correct       |
| TANATRIL                                           | brand    | resolve  | ramipril                | match (exact)              | RAMIPRIL                                               | correct       |
| VALACLOR 40                                        | brand    | resolve  | valsartan               | match (exact)              | VALSARTAN                                              | correct       |
| IBUPROFENE LYSINE                                  | dci_form | resolve  | ibuprof├¿ne              | match (exact)              | IBUPROFENE LYSINE                                      | silent_errors |
| AMOXICILLINE SODIQUE                               | dci_form | resolve  | amoxicilline            | match (exact)              | AMOXICILLINE SODIQUE                                   | silent_errors |
| AZITHROMYCINE DIHYDRATE                            | dci_form | resolve  | (empty)                 | match (exact)              | AZITHROMYCINE DIHYDRATE                                | unscored      |
| AZITHROMYCINE DIHYDRATEE EXPRIMEE EN AZITHROMYCINE | dci_form | resolve  | (empty)                 | match (exact)              | AZITHROMYCINE DIHYDRATEE EXPRIMEE EN AZITHROMYCINE     | unscored      |
| AMOXICILLINE SOUS FORME TRIHYDRATEE                | dci_form | resolve  | amoxicilline            | match (exact)              | AMOXICILLINE SOUS FORME TRIHYDRATEE                    | silent_errors |
| METRONIDAZOLE BENZOATE EXPRIME EN METRONIDAZOLE    | dci_form | resolve  | m├®tronidazole           | match (exact)              | METRONIDAZOLE BENZOATE EXPRIME EN METRONIDAZOLE        | silent_errors |
| IBUPROFENE SOUS FORME DE LYSINATE D'IBUPROFENE     | dci_form | resolve  | ibuprof├¿ne              | match (exact)              | IBUPROFENE SOUS FORME DE LYSINATE D IBUPROFENE         | silent_errors |
| AMLODIPINE SOUS  FORME BESYLATE                    | dci_form | resolve  | amlodipine              | match (exact)              | AMLODIPINE SOUS FORME BESYLATE                         | silent_errors |
| PANADOL-1G                                         | other    | resolve  | parac├®tamol             | match (exact)              | PARACETAMOL                                            | correct       |
| HUBIFFEN                                           | typo     | resolve  | ibuprof├¿ne              | match (fuzzy)              | IBUPROFENE                                             | correct       |
| VALACLORe 40                                       | typo     | resolve  | valsartan               | match (fuzzy)              | VALSARTAN                                              | correct       |
| METRONIDQZAZOLE-MM                                 | typo     | resolve  | m├®tronidazole           | match (exact)              | METRONIDAZOLE                                          | correct       |
| TANNATRIL                                          | typo     | flag     | ramipril                | match (fuzzy)              | RAMIPRIL                                               | silent_errors |
| AMOXICILLINNE SOUS FORME TRIHYDRATEE               | typo     | resolve  | amoxicilline            | match (fuzzy)              | AMOXICILLINE SOUS FORME TRIHYDRATEE                    | silent_errors |
| AMLODIPINNE SOUS  FORME BESSYLATE                  | typo     | resolve  | amlodipine              | match (fuzzy)              | AMLODIPINE SOUS FORME BESYLATE                         | silent_errors |
| TANATRIL 200                                       | other    | flag     | ramipril                | not_found                  |                                                        | flagged       |
| VALACLOR 50                                        | other    | flag     | valsartan               | ambiguous (digit_mismatch) | VALSARTAN                                              | correct       |
| ASPICAL                                            | typo     | flag     | acide ac├®tylsalicylique | match (fuzzy)              | ACETYLSALICYLATE DE DL LYSINE/ ACIDE ACETYLSALICYLIQUE | silent_errors |
| BONACCOR                                           | typo     | resolve  | bisoprolol              | match (fuzzy)              | BISOPROLOL FUMARATE                                    | silent_errors |
| BISOTABE                                           | typo     | resolve  | bisoprolol              | match (fuzzy)              | BISOPROLOL FUMARATE                                    | silent_errors |

## Reading after the run (post hoc, one reader, not a score)

- Primary result above is unchanged: 14 correct, 1 flagged, 12 silent errors, n = 27 scored.
- By reading the table, 10 of the 12 silent errors return the right substance as a longer dictionary string (6 dci_form rows, AMOXICILLINNE, AMLODIPINNE, BONACCOR, BISOTABE); the exact-DCI rule counts them as errors. Dictionary rows not checked.
- 2 of the 12 are expected flags answered as a fuzzy match: TANNATRIL, ASPICAL.
- Matcher and rule were not changed after the run.
