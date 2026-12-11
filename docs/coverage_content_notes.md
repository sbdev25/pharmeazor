# Coverage: what each source really contains

Companion to docs/coverage_table.md (generated 2026-11-28, 37 documents).
"Found" is not "ingested", and "ingested" is not "useful content". This file
adds the third layer. Facts come from the database, the manifests and a
heading scan of the stored texts (a heading string present in the text does
not mean the section is complete). Nothing here is a drug fact.

## By source

- ANPP (level 1): RCPs with sections. Ibuprofene: the only ANPP document is a
  topical gel (GELFEN), so it does not cover oral ibuprofen.
  Clarithromycine, amoxicilline, ramipril: not found by hand on 2026-11-15 (M2 queries); final time-limited search pending (teacher, 2026-11-28), result not yet recorded. Valsartan: combinations only (HOLD, not ingested).
- Ministry nomenclature (level 2): names, forms, dosages, holder, status.
  No clinical text (no indications, contraindications or interactions).
- ANSM Thesaurus (level 3): interactions only, not counted as a content source.
- Pharm'Net (level 4): paracetamol (BIOCARE) and amoxicilline (BIOPAMOX) are
  ingested. Ramipril (TRIATEC) is found but excluded for poor OCR.
- DailyMed (level 3): US labels in English, a complement and never a substitute
  for the Algerian source. Ingested 2026-11-26 (14 documents).
- EMA: not ingested. Ibuprofene: only IV neonatal products (HOLD).

## DailyMed content by drug (heading scan of the stored text)

- Prescribing-information style, with indications, contraindications, dosage
  and administration, drug interactions and warnings headings: amlodipine,
  amoxicilline, bisoprolol (Sun), clarithromycine (2), metronidazole, ramipril,
  valsartan (2). Bisoprolol (ANI) has no dosage and administration heading.
  Amoxicilline and ramipril labels have no Patient Information section
  (manifest notes).
- Short OTC Drug Facts style, with directions and warnings only (no
  contraindications or interactions heading): paracetamol, ibuprofene,
  acide acetylsalicylique (2). These count as a source but add little for
  contraindication or interaction questions.

## Open provenance points

- Paracetamol DailyMed: manifest says CVS Pharmacy, the printed label says
  Unit Dose Solutions, Inc.
- Metronidazole DailyMed: manifest says Enovachem, the printed label says
  Asclemed USA, Inc.
  Both are to be corrected in the manifest notes after M2 checks them.
- Clarithromycine DailyMed (2 labels): M1 opened the URL and the file
  downloads; the content was not compared with the stored copy.
- Ramipril DailyMed: the file name says ZYDUS, the printed company is Rising
  Pharma Holdings (M1 opened the same URL and found the same company).

## Count per drug (content sources: ANPP, ministry, Pharm'Net, DailyMed)

paracetamol 4; ibuprofene, acide acetylsalicylique, metronidazole, bisoprolol,
amlodipine, amoxicilline 3; clarithromycine, ramipril, valsartan 2. ANSM and
EMA are not counted. Ibuprofene's count includes an ANPP topical gel.
