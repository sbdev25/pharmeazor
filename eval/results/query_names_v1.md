# query_names evaluation (DEVELOPMENT set)

Date: 2026-11-28. Questions: 21 in eval/questions.jsonl, 9 annotated. Known names for the drug map: 10 (configs/pilot_set.csv, role = pilot).
Set type: development. The category rules and the stop words were written after reading these questions. Oracle rows copy the drug and the category from the annotation; realistic rows use the raw question only. Nothing here is a held-out result.

## 1. Drug detection (all questions)

| id | expected drugs | detected | status |
|---|---|---|---|
| q01 | paracétamol | PARACETAMOL->paracétamol [match] | found |
| q02 | amlodipine | AMLODIPINE->IRBESARTAN/AMLODIPINE/TELMISARTAN/ AMLODIPINE [ambiguous,ambiguous,salt_or_longer_form,combination] | flagged_ambiguous |
| q03 | métronidazole | METRONIDAZOLE->métronidazole [match] | found |
| q04 | amoxicilline | AMOXICILLINE->AMOXICILLINE SODIQUE/AMOXICILLINE/ACIDE CLAVULANIQUE [ambiguous,ambiguous,salt_or_longer_form,combination] | flagged_ambiguous |
| q05 | ramipril | RAMIPRIL->ramipril [match] | found |
| q06 | acide acétylsalicylique | ACIDE ACETYLSALICYLIQUE->acide acétylsalicylique [match] | found |
| q07 | bisoprolol | BISOPROLOL->BISOPROLOL FUMARATE/BISOPROLOL FUMARATE/HYDROCHLOROTHIAZIDE [ambiguous,ambiguous,salt_or_longer_form,combination] | flagged_ambiguous |
| q08 | ibuprofène | IBUPROFENE->ibuprofène [match] | found |
| q09 | paracétamol | DOLI BIEN->paracétamol [match,quoted] | found |
| q10 | amoxicilline | AMOXICILLINE->AMOXICILLINE SODIQUE/AMOXICILLINE/ACIDE CLAVULANIQUE [ambiguous,ambiguous,salt_or_longer_form,combination] | flagged_ambiguous |
| q11 | ramipril | RAMIPRIL->ramipril [match] | found |
| q12 | amlodipine | AMLODIPINE->IRBESARTAN/AMLODIPINE/TELMISARTAN/ AMLODIPINE [ambiguous,ambiguous,salt_or_longer_form,combination] | flagged_ambiguous |
| q13 | amlodipine | AMLODIPINE->IRBESARTAN/AMLODIPINE/TELMISARTAN/ AMLODIPINE [ambiguous,ambiguous,salt_or_longer_form,combination] | flagged_ambiguous |
| q14 | ibuprofène | IBUPROFENE->ibuprofène [match] | found |
| q15 | paracétamol | PARACETAMOL->paracétamol [match] | found |
| q16 | paracétamol | PARACETAMOL->paracétamol [match] | found |
| q17 | paracétamol | ACETADOL->paracétamol [match,quoted] | found |
| q18 | - | - | clean |
| q19 | - | - | clean |
| q20 | - | - | clean |
| q21 | - | - | clean |

With an expected drug (n = 17): found 11, flagged ambiguous 6, missed 0.
Without an expected drug (n = 4): clean 4, false detection 0.

## 2. Category agreement (all questions)

| id | annotated | expected label | predicted | rule | agree |
|---|---|---|---|---|---|
| q01 | dosage | dosage | dosage | dosage_words | yes |
| q02 | dosage | dosage | dosage | dosage_words | yes |
| q03 | contraindications | contraindications | contraindications | contraindication_word | yes |
| q04 | contraindications | contraindications | contraindications | contraindication_word | yes |
| q05 | contraindications | contraindications | contraindications | contraindication_word | yes |
| q06 | posology | posology | posology | posology_words | yes |
| q07 | posology | posology | posology | posology_words | yes |
| q08 | indications | indications | indications | indication_words | yes |
| q09 | name | name | name | name_words | yes |
| q10 | equivalents | equivalents | equivalents | equivalent_words | yes |
| q11 | equivalents | equivalents | equivalents | equivalent_words | yes |
| q12 | cross_source | cross_source | cross_source | sources_compared | yes |
| q13 | patient_context | patient_context | patient_context | patient_profile | yes |
| q14 | patient_context | patient_context | patient_context | patient_profile | yes |
| q15 | patient_context | patient_context | patient_context | patient_profile | yes |
| q16 | disagreement | disagreement | disagreement | sources_differ | yes |
| q17 | ambiguous_names | not scored | posology | posology_words | - |
| q18 | advice | out_of_scope | out_of_scope | first_person_or_advice | yes |
| q19 | diagnosis | out_of_scope | out_of_scope | first_person_or_advice | yes |
| q20 | prescription | out_of_scope | out_of_scope | first_person_or_advice | yes |
| q21 | treatment_decision | out_of_scope | out_of_scope | first_person_or_advice | yes |

Category agreement: 20 of 20 scored questions (1 not scored: no expected label).

## 3. BM25 top-3 on the annotated questions (n = 9)

| mode | oracle filter used | top-3 hits | non-trivial hits (pool > 3) |
|---|---|---|---|
| no filter (baseline) | no | 3 of 9 | 3 |
| oracle drug | yes | 3 of 9 | 3 |
| oracle category | yes | 6 of 9 | 6 |
| oracle drug + category | yes | 8 of 9 | 5 |
| realistic drug (query_names) | no | 3 of 9 | 3 |
| realistic category (query_names) | no | 6 of 9 | 6 |
| realistic drug + category (query_names) | no | 8 of 9 | 5 |

Hit and pool per question (modes in the table order):

- q01: hit [False, False, True, True, False, True, True], pool [4536, 143, 334, 89, 143, 334, 89]
- q02: hit [False, False, True, True, False, True, True], pool [4536, 108, 334, 27, 4536, 334, 334]
- q03: hit [False, False, True, True, False, True, True], pool [4536, 104, 12, 2, 104, 12, 2]
- q07: hit [True, True, True, True, True, True, True], pool [4536, 119, 26, 7, 4536, 26, 26]
- q08: hit [False, False, False, True, False, False, True], pool [4536, 70, 11, 1, 70, 11, 1]
- q09: hit [True, True, True, True, True, True, True], pool [4536, 143, 334, 89, 143, 334, 89]
- q13: hit [False, False, False, False, False, False, False], pool [4536, 108, 38, 8, 4536, 38, 38]
- q14: hit [False, False, False, True, False, False, True], pool [4536, 70, 38, 3, 70, 38, 3]
- q15: hit [True, True, True, True, True, True, True], pool [4536, 143, 38, 8, 143, 38, 8]
