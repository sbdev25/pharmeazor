# Sources and legal conditions

Author: M2. Status: draft of 2026-11-15, corrected 2026-11-18 for the new ministry file. It rests on docs/source_audit.md and docs/anpp_finding.md, and will change when the teacher answers the open questions in section 6.
## 1. Purpose and method

Pharmeazor builds a knowledge base from drug documents that other people publish. This chapter records, for each of the 8 sources (the audit groups DailyMed and EMA in one row), what we checked before using it, what we found, and why we collect it by hand or not at all.

For every source we looked at four things, on a stated date, and saved the evidence in `docs/evidence/`:
- the `robots.txt` of each host (copy of the file or screenshot);
- the terms of use or legal notice (screenshot or copied text);
- whether a login is required;
- the copyright notice in the footer.

We applied the teacher's three-case rule (reply of 2026-11-14):

| Case | Situation | What we do |
|---|---|---|
| 1 | robots.txt or terms forbid automation | Manual collection, few documents; keep source, URL and date |
| 2 | Nothing forbids it | Limited, respectful automation (cache, 1-3 s delay, no heavy crawling); M1 reviews any script first; dated copies of robots.txt and terms in docs/evidence/ |
| 3 | Conditions unclear | Manual, minimal, study only, never republish, always show source and date |

Two principles guided the readings:
- **An open robots.txt is not permission.** It tells crawlers which paths to avoid. It says nothing about the right to reuse content.
- **Missing terms mean unclear, not allowed.** A site with no terms page and an "all rights reserved" notice falls in case 3.

## 2. Summary

| Source | Authority level | Case | What we do |
|---|---|---|---|
| ANPP (RCP) | 1 | 3 | Manual, minimal, study only |
| Ministry nomenclature | 2 | 3 | Manual; one file downloaded by hand (2026-08 version) |
| ANSM Thésaurus | 3 | 2 | One PDF downloaded by hand and parsed offline; no automation planned |
| DailyMed | 3 | 3 | Manual, small sample only |
| EMA | 3 | 3 | Manual, small sample only |
| Pharm'Net | 4 | 3 | Manual, small leaflet sample; its interactions are never used |
| MEDAlgérie | 4 | 3 | Study only; no registration |
| dzair-pharma | 4 | 1 | Not collected or used without the teacher's agreement |

No source is classified as automated, so no collector makes a live HTTP request. Collectors read files saved by hand.

## 3. Source by source

**ANPP (rcp.anpp.dz).** On 2026-11-10 robots.txt blocked nothing relevant (empty `Disallow:` on rcp.anpp.dz; only `/wp-admin/` on anpp.dz). No terms or legal link was found in the footers on 2026-11-10 and again on 2026-11-15, and both footers say "All Rights Reserved". We could not say that nothing forbids automation, so the source is case 3. It is also our only candidate for level 1, which is why we did not take a risk on it. We collected by hand (section 5).

**Ministry nomenclature.** robots.txt on both hosts (www.miph.gov.dz and miph.gov.dz) contained only a Yoast block with an empty `Disallow:` (nothing forbidden) on 2026-11-09; the www host returned the same text on 2026-11-20. No terms page was found on 2026-11-09 nor on 2026-11-20. The teacher's project file said the list page forbids robots; our own check did not confirm it. Case 3. The file used is the national nomenclature at 31 August 2026, downloaded by hand by M2 (PROVENANCE.txt records 2026-11-18; first save possibly 2026-11-09, unverified). The superseded 560-row file has no established download date ("date non établie"): a file modified time is not a download date. File clean_NOMENCLATURE.VERSION.AOUT_.2026-.xlsx, SHA-256 950617AAF9FC1417BE4FD9624A7F880C6AA753D91CBFA8D903A9646969C65DEE, computed by M2 on 2026-11-22 on the local copy, not independently verified by M1; 5425 rows in the first sheet only ("Nomenclature Aout 2026") of this file (download date as stated above); provenance in data/raw/nomenclature/PROVENANCE.txt. The table derived from it is used for name normalization only; it contains no posology, indications or side effects. The file also has two more sheets (not renewed, withdrawn products) that are not parsed yet.

**ANSM Thésaurus.** robots.txt allows everything. The legal notice, as we read it on 2026-11-10 (screenshot ansm_legal_2026-11-10.png), does not restrict automated access; it sets reuse conditions: no alteration, meaning not distorted, source and date of last update stated. That makes it case 2 per our reading (not a teacher confirmation). Dated evidence on develop: ansm_robots_2026-11-10.txt and ansm_www_robots_2026-11-10.txt (robots.txt copies), ansm_legal_2026-11-10.png and ansm_thesaurus_page_2026-11-10.png (screenshots), ansm_linkedin_2026-11-10.txt. No text copy of the legal notice was saved, only the PNG. We still downloaded the one PDF by hand (version of 15 September 2023, 263 pages). An ANSM LinkedIn post (https://www.linkedin.com/posts/th%C3%A9saurus-des-interactions-m%C3%A9dicamenteuses-share-7491513178405707776-6KFb/; post date not read, about 2026-08-07 judging by the post ID) says this is the last version. We have not verified this on ansm.sante.fr. The teacher accepted its use if the version date stays visible.

**DailyMed.** The root `/robots.txt` redirects to an HTML page, so there is no standard robots.txt; a non-standard file at `/dailymed/robots.txt` says `Disallow: /archives/`. The NLM web policies say non-government content may be protected, and labels are submitted by companies. Case 3.

**EMA.** robots.txt does not disallow the paths we tested. The legal notice allows reproduction with acknowledgement but excludes third-party content, and we cannot tell whether the product information counts as such. Coverage is partial (centrally authorised medicines only). Case 3. Its API needs an OAuth2 registration and its terms say not for business use, so we use neither.

**Pharm'Net.** robots.txt allows the pages we tested. No terms were found and the publisher is a private company. Its footer says its interactions are demonstration data; the teacher agreed we never use them. Case 3. Small manual leaflet samples are accepted.

**MEDAlgérie.** No robots.txt (HTTP 404 on both hosts). The terms page holds only a title and one sentence, and the footer claims copyright (2018). Case 3. We did not register; this waits for the teacher.

**dzair-pharma.** robots.txt disallows `/admin`, `/api/` and `/diff` for all crawlers, and blocks a list of named AI crawlers entirely. Our system is a RAG knowledge base, so we read this as a case 1 refusal. We do not use its API.

## 4. What we did not do

- No document was collected by script. A robots.txt checker (scripts/check_robots.py) sent a few single requests to robots.txt files and policy pages on 2026-11-09 and 2026-11-10; every document was opened and saved by hand in the browser.
- No registration or account creation (MEDAlgérie, EMA API).
- No use of an API (DailyMed, EMA, dzair-pharma `/api/`).
- No workaround of any robots.txt, terms, login or limit.
- No raw documents in Git: PDFs stay in a private folder and a manifest is committed.

## 5. Hand collection from ANPP (2026-11-15)

Method: searches typed by hand in the public search page, results opened one at a time, PDFs saved by hand. No login, CAPTCHA or rate-limit message appeared. Full log: `docs/evidence/anpp_search_tests_2026-11-15.txt`.

Results for the 10 pilot drugs: 7 found, 3 not found (0 results for the queries listed; this does not mean the drug is unregistered); 17 unique RCP documents. All have selectable text, and none is a scanned PDF. Each document title reads "Résumé des caractéristiques du produit". The reserves were also tested: ketoprofene found (1 document), azithromycine not found.

Plain and combination documents (from the "notes" column of the manifest, plus our reading of the composition section of XAMADOL; other documents not tagged "combination" have not been checked against their composition section): paracetamol 5 documents (3 tagged combination: PANADOL EXTRA, RYNZA, XAMADOL), ibuprofene 1, acide acetylsalicylique 1, metronidazole 4 (2 tagged combination), valsartan 2 (both tagged combination with amlodipine, so no plain valsartan document), bisoprolol 2, amlodipine 2. Of the 17 documents, 7 are tagged combination. Valsartan therefore has no plain RCP in our sample, which matters for questions about the single substance.

What enters the knowledge base: `data/manual/manifest_anpp.csv` lists 10 plain-substance RCP documents covering 6 DCI (paracétamol 2, ibuprofène 1, acide acétylsalicylique 1, métronidazole 2, bisoprolol 2, amlodipine 2). The 7 combination documents are held back until their composition section has been read; they will have their own manifest.

Pilot drugs with no plain ANPP document in our sample:

- clarithromycine, amoxicilline and ramipril: 0 results on 2026-11-15 for the queries CLARITHROMYCINE, CLARITHROMYCINE NS, CLARITHROMYCIN; AMOXICILLINE, BIOPAMOX, AMODEX, AMOXICILLIN; RAMIPRIL, TANATRIL, TRIATEC, RAMIPRIL BEKER. This does not mean the drug is unregistered.
- valsartan: found only in 2 combination documents.

The ANPP search page gave different results depending on letter case: "paracétamol" and "paracetamol" returned 0 results while "PARACETAMOL" returned 5. All queries listed above were typed in capitals.

The collection stayed small and manual as case 3 requires. It exceeded our own target of 2-3 documents per drug for paracetamol, metronidazole and amlodipine, because the result lists were short.
Brand names used in some of the queries came from the superseded 560-row list; the DCI queries and the 17 documents are not affected.

### 5.1 What is in the database (per M1's counts of 2026-11-22)

- ANPP (level 1, pdf-text): 10 documents on 6 DCI (paracétamol 2, ibuprofène 1, acide acétylsalicylique 1, métronidazole 2, bisoprolol 2, amlodipine 2).
- Ministry nomenclature (level 2, table): 10 documents, one per pilot drug.
- Pharm'Net (level 4): amoxicilline 1 (BIOPAMOX, 32 pages). The DOLIPRANE and TRIATEC scans were found but excluded after OCR tests.
- ANSM: ingested by hand (Thésaurus version 15 September 2023, per M1). DailyMed: nothing ingested.
- clarithromycine, amoxicilline and ramipril: not found on ANPP (0 results for the queries listed on 2026-11-15), never "unregistered".

## 6. Limits, team decisions and open questions

- Our readings are based on the evidence of 2026-11-09, 2026-11-10, 2026-11-15 and 2026-11-20. Conditions can change.
- The cases for dzair-pharma (1), ANSM (2) and EMA (3) are our own readings of the evidence, to be confirmed.

### 6.1 Teacher's reply on the method (2026-11-14)

The teacher's reply sets a three-case rule for every source:

1. robots.txt or terms forbid automation: collect manually (few documents) and keep source, URL and date.
2. Nothing forbids it: limited, respectful automation is accepted (cache, delays, no heavy crawling), with a dated copy of robots.txt and terms.
3. Conditions unclear: manual, minimal, for study only; never republish; always show source and date.

Other points of the same reply: excluding the Pharm'Net demo data is right; the ANSM 2023 data is usable if the version date stays visible in the provenance and in the answers; small manual samples are accepted to build and test parsers and OCR; the requirement stays at least 3 sources including one official, automating where allowed.

Teacher reply of 2026-11-14: three-case rule. It does not name ANPP. ANPP is treated as case 3 by team decision, because its conditions are unclear (manual, minimal, study only, never republished, source and date always shown). No separate ANPP-specific reply from the teacher is documented.

Drug-list instruction. Source: platform resources page, drug-list instructions (« choisissez oui, non ou à vérifier dans la colonne "Présent dans la nomenclature algérienne ?" »). Standing instruction, undated. It applies to the drug list only, not to sources. The drug list is a starting point, not a source of medical truth; ATC codes are confirmed with an official source.

### 6.2 Team decisions

- dzair-pharma is dropped: no collection, manual and minimal study only.
- MEDAlgérie: no registration; study only, unless the teacher gives a dated yes.
- Nomenclature columns LISTE, P1, P2, TYPE, STATUT and the extra sheets (not renewed, withdrawn): M2 documents what the file contains (names, distinct values, counts) in a study note; we do not interpret them.
- Products from the sheets of withdrawn and not renewed products are never shown as registered equivalents.

### 6.3 Question for the teacher, not yet answered

1. May we reuse the national nomenclature list downloaded by hand?

Answered: teacher reply of 2026-11-21, per M1. The pilot of 10 drugs is accepted for the requirement "3 sources including 1 official", on these conditions: at least 3 sources including one official, a full coverage table with "source absente" where a source has nothing, and nothing completed from memory.

## 7. Rules for the system

- Every document keeps its source, URL, collection date and authority level.
- Information without a source is never displayed.
- Any answer built on the ANSM Thésaurus shows the version date (September 2023) and does not present it as current.
- The original wording of source texts is kept; we never alter it.
- Lower-trust sources are always flagged as such. Nothing is republished.
- Any answer that uses a document from the European Medicines Agency (EMA) names the agency, gives the document URL and the month and year of access, and states that this is European information that can differ from the Algerian one. The officially adopted Algerian text prevails.
- Any answer that uses a DailyMed label says "NLM / DailyMed, US label, complement only", and shows the label date and the source. Our EMA search was done by hand on 2026-11-21. The two ibuprofène documents found there are out of scope for the 3-source gate and are not counted as a source for ibuprofène in the report.