# Reconciliation design note

Author: M2. Status: design only (no code), draft of 2026-11-15, corrected 2026-11-18. It will be revised after the teacher answers the questions in section 8 and after section extraction (Week 3) shows what we can really compare.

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

Open point: the first row of the table only compares names, strengths and forms. A difference there is an identity mismatch, not a clinical disagreement. We keep it as a separate type and do not count it toward the 10 annotated disagreements unless the teacher agrees.

## 5. How the hierarchy decides

Authority levels, higher wins: 1 ANPP, 2 ministry, 3 ANSM / DailyMed / EMA, 4 Algerian professional sites. Forums and blogs are discarded.

Rules:
1. On a value_conflict or level_conflict, the system keeps the value of the higher level and shows the other one flagged with its level.
2. Foreign sources (level 3) complement the Algerian source and never replace it, because a leaflet can differ by country.
3. Same level: no winner. Both are shown, with the sources and the dates.
4. A lower-trust value is never shown alone. It always carries its level, source and collection date.
5. The ANSM Thésaurus always shows its version date (September 2023) and is never presented as current. ANSM itself says up-to-date interaction information is in each RCP and leaflet, which supports ranking the ANPP RCP higher on interactions. ANSM wording is never altered (legal notice).
6. Every number in an answer must appear word for word in the cited passage (number check). A number that cannot be found is blocked.

## 6. How a disagreement is recorded

Proposed file: `eval/disagreements.csv` (listed in the repo structure). It is a new structure, so it needs M1's agreement before anyone relies on it. It keeps the contract's existing names (doc_id, source_name, authority_level, collected_at) and adds no new meaning to them.

| Column | Content |
|---|---|
| disagreement_id | Stable id, for example D001 |
| drug_dci | Normalized DCI |
| field | indications / contraindications / posology / interactions / identity |
| scope | Strength, form and population compared |
| type | value_conflict / level_conflict (others are not counted) |
| source_a, doc_id_a, passage_id_a, level_a, collected_at_a | First source |
| excerpt_a | Verbatim excerpt (short) |
| source_b, doc_id_b, passage_id_b, level_b, collected_at_b | Second source |
| excerpt_b | Verbatim excerpt (short) |
| source_version | Version date when a source has one (ANSM) |
| winner | doc_id of the kept source, or "none" at the same level |
| reason | One sentence, naming the rule of section 5 |
| status | candidate / annotated / rejected |
| annotator, annotated_at | Who confirmed it and when |
| notes | Free text |

Rules:
- Excerpts are copied exactly (cleaning may fix whitespace only; numbers never change). They are short; we do not republish whole documents.
- Only rows with status annotated count toward the 10.
- Detection may propose candidates automatically. A human confirms every annotated row.

## 7. Detection pipeline (Week 4)

1. Align: same normalized DCI, then same strength, form and population.
2. Match sections between the two documents (needs the section splitter).
3. Extract comparable facts: numbers with units, interaction levels, contraindication items.
4. Compare with deterministic rules where possible. The language model is used only to help classify wording, with every call cached and counted (limits: 30 requests/minute, 1,000 requests/day).
5. Write candidates to disagreements.csv; a team member reviews and sets the status.
6. The answer module reads annotated rows and shows the winner, the conflict and the flagged lower-trust source.

Dependencies: name normalization (M5), section extraction (M3, M4), passages and ids (M1), number checker (M1, M5).

## 8. Where real disagreements may come from, and risks

The corpus is small and collected by hand, so finding 10 real disagreements is a risk.

- Candidate drugs: those with several ANPP documents (paracetamol, metronidazole, amlodipine, bisoprolol). Many of these documents differ in strength, so they may be scope differences, not disagreements. We only check, we do not assume.
- ANPP RCP vs ANSM Thésaurus on the interaction level for pairs of pilot drugs.
- ANPP vs the Pharm'Net leaflet samples. After M3's check (2026-11-15) only one product has documents in both sources: DOLIPRANE 2,4 % (ANPP RCP with text; Pharm'Net leaflet, image-based, needs OCR). The other two Pharm'Net documents (BIOPAMOX, TRIATEC) have no ANPP counterpart. An RCP and a leaflet are different document types, so we compare only the sections that both contain. These names came from the superseded 560-row file and will be re-checked with the new table.
- One example to check before calling it anything: ANPP has a document named FLAGYL. Whether the 2026-08 nomenclature has a matching entry, and with which strength and form, has not been checked yet; the earlier statement was based on the superseded 560-row file.
Questions for the teacher (via M1):
1. Does a difference between two level 1 documents (two manufacturers) count as a disagreement?
2. Does a difference between an ANPP RCP and the ANSM Thésaurus on an interaction level count?
3. Do identity mismatches (name, strength, form) between ANPP and the ministry count, or only clinical fields?
4. Is the 10-disagreement target still required if the pilot corpus covers 7 of 10 drugs?

## 9. Out of scope

- Any code (this is a design note).
- Deciding medical truth. The system ranks sources by authority; it does not judge which value is clinically correct.