# Reconciliation design note

Author: M2. Status: design only (no code), draft of 2026-11-15, corrected 2026-11-18, revised 2026-11-22 after M1's review. The decisions of 2026-11-22 are in section 8. It will be revised again after section extraction (Week 3) shows what we can really compare.

## 1. Goal

When two sources disagree about the same drug, the system must:
1. detect it,
2. show it,
3. keep the information of the most reliable source and say why,
4. never show a lower-trust source without saying so.

It must also be possible to record real disagreements by hand: the project requires at least 10, spotted and annotated by us.

## 2. What is a disagreement (and what is not)

Compare only like with like: same drug (normalized DCI), same strength, same pharmaceutical form, same population (adult, child, renal impairment, etc.) when the passage states one.

| Type | Meaning | Is it a disagreement? |
|---|---|---|
| value_conflict | Same field, same scope, different value (a number, a level, a listed item) | Yes |
| level_conflict | Same pair of drugs, different interaction level between two sources | Yes |
| omission | One source states something, the other is silent | No. Displayed as "not confirmed by source X", never as a conflict |
| scope_difference | Different strength, form or population (for example two entries with different strengths) | No. Not compared |
| wording_difference | Same fact, different wording | No |

Two points that need care:
- Two documents from the same level (for example two ANPP RCPs from different manufacturers for the same DCI, strength and form) can disagree too. The hierarchy cannot decide between them. The system shows both and says it cannot rank them.
- "No interaction found" or "silent" is never presented as safe or as agreement.

## 3. What each source can be compared on

Based on what we saw in the sources (see docs/source_audit.md):

| Source | Level | Fields available for comparison |
|---|---|---|
| ANPP RCP | 1 | Identity, indications, contraindications, posology, interactions, adverse effects (to be confirmed after section extraction) |
| Ministry nomenclature | 2 | Brand, DCI, form, strength, packaging, registration number, holder, registration dates, and columns whose meaning is not stated in the file (LISTE, P1, P2, TYPE, STATUT; not interpreted). No posology, indications or side effects. Products listed in the sheets of not renewed or withdrawn products must never be presented as registered equivalents. |
| ANSM Thésaurus (version 15 Sept 2023) | 3 | Interactions with 4 levels |
| DailyMed, EMA | 3 | Leaflet sections (small manual samples; leaflets differ by country) |
| Pharm'Net leaflets | 4 | Leaflet sections (small manual sample; its interactions are never used) |
| MEDAlgérie, dzair-pharma | 4 | Study only; not compared unless the teacher agrees |

## 4. Fields compared

| Field | Compared across | How |
|---|---|---|
| Identity: DCI, strength, form | ANPP vs ministry | Deterministic, after name normalization (M5) |
| Maximum dose and other posology numbers | ANPP vs level 3 and 4 leaflets | Numbers and units extracted from the cited passage, units normalized, then compared |
| Contraindications | ANPP vs level 3 and 4 leaflets | List of items extracted from the section; compared item by item; reviewed by hand |
| Interactions (level) | ANPP interaction section vs ANSM | Same pair of substances; compare the level and the wording |
| Interactions (existence) | ANPP vs ANSM | A pair present in one and absent in the other is an omission, not a conflict |
| Adverse effects | Optional, later | Only if time allows |

A difference in the first row (names, strengths, forms) is an identity mismatch, not a clinical disagreement. Decision of 2026-11-22 (M1, section 8): identity mismatches are recorded separately and do not count toward the 10 annotated disagreements.

## 5. How the hierarchy decides

Authority levels, higher wins: 1 ANPP, 2 ministry, 3 ANSM / DailyMed / EMA, 4 Algerian professional sites. Forums and blogs are discarded.

Rules:
1. On a value_conflict or level_conflict, the system keeps the value of the higher level and shows the other one flagged with its level.
2. Foreign sources (level 3) complement the Algerian source and never replace it, because a leaflet can differ by country.
3. Same level: no winner. Both are shown, with the sources and the dates.
4. A lower-trust value is never shown alone. It always carries its level, source and collection date.
5. The ANSM Thésaurus always shows its version date (15 Sept 2023) and is never presented as current. M2's reading (2026-11-22, not a quote, not confirmed by the teacher): ANSM itself says up-to-date interaction information is in each RCP and leaflet, which would support ranking the ANPP RCP higher on interactions. ANSM wording is never altered (legal notice).
6. Every number in an answer must appear word for word in the cited passage (number check). A number that cannot be found is blocked.

## 6. How a disagreement is recorded

File: `eval/disagreements.csv`. It exists on develop with a header and no rows. Its column names are the contract (M1 review, 2026-11-22); we do not rename or remove them.

Contract columns (as on develop):

| Column | Content (our reading of the names; M1 to confirm) |
|---|---|
| disagreement_id | Stable id, for example D001 |
| drug_dci | Normalized DCI |
| field | indications / contraindications / posology / interactions |
| source_a_name, source_a_authority | First source and its authority level |
| source_a_value | The compared value (number with unit, level, listed item) |
| source_a_passage | Short verbatim excerpt |
| source_a_doc_id | doc_id of the document in the database |
| source_b_name, source_b_authority, source_b_value, source_b_passage, source_b_doc_id | Same for the second source |
| retained_source | Source kept by the hierarchy, or "none" at the same level |
| reason | One sentence naming the rule of section 5 |
| annotator, annotated_at | Who confirmed it and when |
| status | candidate / annotated / rejected |

Optional columns, added at the end and allowed to stay empty:

| Column | Content |
|---|---|
| scope | Strength, form and population compared |
| type | value_conflict / level_conflict (other types are not counted) |
| source_version | Version date when a source has one (ANSM: "15 Sept 2023") |

The collection date is not a column: it is read from the document record through the doc_id.

Rules:
- Excerpts are copied exactly (cleaning may fix whitespace only; numbers never change). They are short; we do not republish whole documents.
- Only rows with status annotated count toward the 10.
- Detection may propose candidates automatically. A human confirms every annotated row.
- A disagreement is recorded only when both passages were read in the saved documents and the pair was derived from the database. No disagreement is written from memory, from a model's answer, or from a drug fact we remember.

## 7. Detection pipeline (Week 4)

1. Align: same normalized DCI, then same strength, form and population.
2. Match sections between the two documents (needs the section splitter).
3. Extract comparable facts: numbers with units, interaction levels, contraindication items.
4. Compare with deterministic rules where possible. The language model is used only to help classify wording, with every call cached and counted (limits: 30 requests/minute, 1,000 requests/day).
5. Write candidates to disagreements.csv; a team member reviews and sets the status.
6. The answer module reads annotated rows and shows the winner, the conflict and the flagged lower-trust source.

Dependencies: name normalization (M5), section extraction (M3, M4), passages and ids (M1), number checker (M1, M5).

## 8. Decisions and current data

### 8.1 Decisions (team decisions by M1, 2026-11-22; not the teacher's words)

- Q1: Yes. Two level 1 documents that differ on the same DCI, strength and form count as a disagreement.
- Q2: Yes. ANPP vs ANSM on an interaction level counts, always with the ANSM version date ("15 Sept 2023").
- Q3: No. Identity mismatches between ANPP and the ministry are recorded separately and do not count toward the 10.
- Q4 (pilot size), teacher reply of 2026-11-21, per M1: a 10-drug pilot is accepted, with at least 3 sources including 1 official, a full coverage table, and "source absente" for what is not found, never filled from memory. This is no longer an open question.
- No disagreement is ever written from memory.

### 8.2 Data available (counts from docs/coverage_table.md, generated 2026-11-25 from the database of 23 documents; updated by M2 on 2026-11-27)

| Source | Level | Format | Documents (as in the coverage table) |
|---|---|---|---|
| ANPP | 1 | pdf-text | 10 documents on 6 DCI: paracétamol 2, ibuprofène 1, acide acétylsalicylique 1, métronidazole 2, bisoprolol 2, amlodipine 2 |
| Ministry nomenclature | 2 | table | 10 documents, one per pilot drug (plain DCI for 7, salt form for amoxicilline, bisoprolol, amlodipine) |
| Pharm'Net | 4 | leaflet | paracétamol 1, amoxicilline 1 (BIOPAMOX). Ramipril: found, excluded (OCR) |
| ANSM Thésaurus (15 Sept 2023) | 3 | table | 1 document, interactions only. Distinct pairs under the drug name: clarithromycine 17, acide acétylsalicylique 17, métronidazole 6, paracétamol 2, amlodipine 1 |
| DailyMed | 3 | leaflet | Ingested (US labels, level 3, English): 14 documents, per M1 on 2026-11-28 (manifest #105, passage cutter #106) |
| EMA | 3 | leaflet | Nothing ingested |

- 23 documents in the table of 2026-11-25 (10 ANPP, 10 ministry, 2 Pharm'Net, 1 ANSM). Per M1 (2026-11-28) the real database now has 37 documents (the same plus 14 DailyMed); M1 is regenerating the coverage table.
- Replay of manifest_anpp.csv on 2026-11-22: new=0 duplicate=10 failed=0.
- Pharm'Net DOLIPRANE and TRIATEC scans: found, excluded (OCR), tested by M1 on 2026-11-22 (TRIATEC confidence 58.7; DOLIPRANE dosing table corrupted).
- Not found on ANPP with our queries: clarithromycine, amoxicilline, ramipril ("not found" means no result for those queries, not "unregistered"). Valsartan appears only in combination documents, which are not ingested.
- The ANSM pair count is a name match, not class membership.
- The two EMA ibuprofen documents (IV, premature newborns) are out of scope and are never compared with ANPP.

### 8.3 Pairs this data allows

- Two ANPP documents on the same DCI: paracétamol, métronidazole, bisoprolol, amlodipine. They are candidates under Q1 only if strength and form are the same; otherwise they are a scope_difference and are not compared.
- ANPP vs ANSM (Q2): now possible by name for four drugs that have both an ANPP document and ANSM rows: paracétamol, acide acétylsalicylique, métronidazole, amlodipine. These are candidates only. No disagreement is claimed until both passages are read in the saved documents.
- ANPP vs Pharm'Net: not possible, BIOPAMOX (amoxicilline) has no ANPP counterpart.
- ANPP vs ministry: identity only; recorded separately and not counted (Q3).
- DailyMed pairs (US labels, English): now possible; none recorded yet.

No pair is recorded yet. A pair is added to eval/disagreements.csv only after both passages are read in the saved documents and the pair is derived from the database.

### 8.4 Risk

The corpus is small and collected by hand, so finding 10 real disagreements remains a risk. Q1 widens what counts, but the pairs above depend on strength and form, which we have not read yet.

### 8.5 Two worked examples (decision not to record)

Source of the quotes: the extraction pairs_for_m2.txt (built 2026-11-26, per M1). The sentences below are copied by script and checked as identical after whitespace normalisation only.

**Example 1: metronidazole + busulfan, field interactions.**

- ANPP (doc_53b8d726b64e, passage doc_53b8d726b64e-00007, page 5): "Avec le busulfan à fortes doses : doublement des concentrations de busulfan par le métronidazole."
- ANSM Thesaurus (doc_de429fd7decd, csv_row 525, version 15 Sept 2023, level "Association DECONSEILLEE"): same sentence.
- Decision: not recorded, no disagreement. The wording is identical.

**Example 2: metronidazole + disulfirame, field interactions.**

- ANPP (doc_53b8d726b64e, passage doc_53b8d726b64e-00007, page 5): "Risque d’épisodes de psychose aiguë ou d’état confusionnel, réversibles à l’arrêt de l’association."
- ANSM Thesaurus (doc_de429fd7decd, csv_row 966, version 15 Sept 2023, level "Association DECONSEILLEE"): same sentence.
- Decision: not recorded, no disagreement. The wording is identical.

**Limits of both examples.** Only the description was compared. The ANSM level is stated in the row. The ANPP level is not stated in the passage that holds the pair: the heading "Associations déconseillées" is in passage doc_53b8d726b64e-00005 (page 4), the pair is in -00007 (page 5), and a page-header passage (-00006) lies between them. "Same level" is therefore an inference from heading order, not a verified fact. Only one of the two ANPP métronidazole documents (doc_53b8d726b64e) was read for these pairs; doc_662b313ac9f2 was not compared. These examples are not counted among the 10 disagreements.

## 9. Out of scope

- Any code (this is a design note).
- Deciding medical truth. The system ranks sources by authority; it does not judge which value is clinically correct.