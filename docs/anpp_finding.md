# ANPP finding (M2, Week 2)

Note (2026-11-24): the hand tests of 2026-11-15 were not repeated. They were built on the superseded 560-row nomenclature file. Searches were by DCI and by brand name. A script check on 2026-11-24 against configs/nomenclature.csv (5425 rows, first sheet of clean_NOMENCLATURE.VERSION.AOUT_.2026-.xlsx only; class and dates are not interpreted) found: all 10 DCI used appear in the dci column (7 as an exact match after removing accents; amoxicilline, bisoprolol and amlodipine only inside a longer DCI string). Of the brand names used as queries and checked, 11 match the brand column exactly (ADFEN, ASPEGIC, CLARITHROMYCINE NS, BIOPAMOX, TANATRIL, TRIATEC, RAMIPRIL BEKER, AZITHROMYCINE BEKER, ZITROMICINE, ZOTRIX, DOLIPRANE) and XYDOL, ROVIL, AMODEX, PANADOL have no exact match, though each appears inside a longer brand name. "No exact match" is not a statement about registration.

Date of hand tests: 2026-11-15. Author: M2. Status: ready for review.

## 1. Decision

ANPP (anpp.dz and rcp.anpp.dz) is classified **MANUAL, case 3 (conditions unclear)** under the teacher's rule of 2026-11-14.

Evidence:
- robots.txt (checked 2026-11-10, files in docs/evidence/): rcp.anpp.dz has an empty `Disallow:`. anpp.dz and www.anpp.dz disallow only `/wp-admin/`.
- Terms: no terms or legal link was found in the footer of either site on 2026-11-10 and on 2026-11-15 (see docs/evidence/anpp_terms_2026-11-15.txt). The footers say "All Rights Reserved" (rcp.anpp.dz: "2025 RCP"; anpp.dz: "2026 ANPP").
- robots.txt is not permission. With no stated terms and an all-rights-reserved notice, we cannot say that nothing forbids automation. The conditions are unclear.

Consequence: manual collection, minimal, study only, never republish, always show source and date. No collector script and no live HTTP request by any tool.

To move to case 2 we need: the teacher's answer, fresh dated copies of robots.txt and terms merged in docs/evidence/, and M1's review of any script before it runs.

## 2. Access findings (hand tests, 2026-11-15)

- No login, CAPTCHA or rate-limit message was seen.
- Each result has a "Voir le RCP" button that opens a PDF with its own direct URL: `https://rcp.anpp.dz/storage/rcp-pdfs/<lab>/<id>.pdf`. The search page URL stays `https://rcp.anpp.dz/?utm_source=`. We record the PDF URL as `source_url`.
- Search behaviour (observed, cause not established): DCI queries in uppercase returned results (`PARACETAMOL`: 5), while the same DCI in lowercase returned 0 (`paracetamol`, `paracétamol`). A brand query returned the same count in uppercase and lowercase (`DOLIPRANE` and `doliprane`: 7). Uppercase DCI queries also matched combinations through the DCI field (RYNZA, XAMADOL).
- After three drugs with 0 results, the search page was checked again with `PARACETAMOL` and worked normally.
- Full query log: docs/evidence/anpp_search_tests_2026-11-15.txt.

## 3. Coverage for the 10 pilot drugs (list confirmed by M1)

"not found" means 0 results for the queries listed, on 2026-11-15. It does not mean the drug is unregistered in Algeria or that ANPP does not hold it. Brand names used as queries come from configs/nomenclature.csv.

| Drug | Status | Queries (results) | Unique RCP documents |
|---|---|---|---|
| paracetamol | found | PARACETAMOL (5) | 5 |
| ibuprofene | found | IBUPROFENE (1); ADFEN, XYDOL, ROVIL (0 each) | 1 |
| acide acetylsalicylique | found | ACIDE ACETYLSALICYLIQUE (1); ASPIRINE (1); ASPEGIC (0) | 1 |
| clarithromycine | not found | CLARITHROMYCINE, CLARITHROMYCINE NS, CLARITHROMYCIN (0 each) | 0 |
| metronidazole | found | METRONIDAZOLE (4) | 4 |
| amoxicilline | not found | AMOXICILLINE, BIOPAMOX, AMODEX, AMOXICILLIN (0 each) | 0 |
| ramipril | not found | RAMIPRIL, TANATRIL, TRIATEC, RAMIPRIL BEKER (0 each) | 0 |
| valsartan | found | VALSARTAN (2) | 2 (both are combinations with amlodipine) |
| bisoprolol | found | BISOPROLOL (2) | 2 |
| amlodipine | found | AMLODIPINE (4, of which 2 were already counted under valsartan) | 2 new |

Totals for the 10 drugs: 7 found, 3 not found, 17 unique RCP documents.

Reserves (tested 2026-11-15; M1 decides whether to use them):

| Drug | Status | Queries (results) | Unique RCP documents |
|---|---|---|---|
| azithromycine | not found | AZITHROMYCINE, AZITHROMYCINE BEKER, ZITROMICINE, ZOTRIX (0 each) | 0 |
| ketoprofene | found | KETOPROFENE (1) | 1 |

With the reserve ketoprofene, the total is 18 unique RCP documents.

## 4. Documents opened (selectable text in all of them, no scan seen)

Every document below carries "RESUME DES CARACTERISTIQUES DU PRODUIT" in its own title. Full URLs and hashes: see the manifest.

| Product | Lab | Pages | DCI as written in the document |
|---|---|---|---|
| DOLIPRANE 2,4 % | PROPHARMAL SPA | 9 | Paracétamol |
| PANADOL 1G | LABORATOIRES DE DIAGNOSTIC MAGHREBINS-LDM | 7 | Paracétamol |
| PANADOL EXTRA | LABORATOIRES DE DIAGNOSTIC MAGHREBINS-LDM | 10 | Paracétamol + caféine |
| RYNZA | BIOPHARM | 11 | Paracétamol/Chlorphenamine |
| XAMADOL | BIOPHARM | 22 | not stated in the title section (section 2 follows directly) |
| GELFEN 5 % | LABORATOIRES DE DIAGNOSTIC MAGHREBINS-LDM | 8 | Ibuprofène |
| ASPIRINE CARDIO | BIOPHARM-SPA | 17 | Acide acétylsalicylique |
| FLAGYL | BIOPHARM-SPA | 10 | not stated in the title section |
| BIODAZOLE | BIOPHARM | 11 | not stated in the title section |
| SPIRADENT | BIOPHARM | 18 | Métronidazole/Spiramycine |
| BISPIRADENT | BIOPHARM-SPA | 19 | Spiramycine/métronidazole |
| EXFORGE | NOVARTIS PHARMA SCHWEIZ AG | 27 | Amlodipine (bésilate), Valsartan |
| MIBRAVAL | LABORATOIRES DE DIAGNOSTIC MAGHREBINS-LDM | 24 | AMLODIPINE BESILATE EXPRIME EN AMLODIPINE/VALSARTAN |
| DETENSIEL | MERCK SANTE S.A.S | 9 | not stated in the title section |
| CARDENSIEL | NOVAPHARM | 10 | not stated in the title section |
| MIBRAL 5 mg | LABORATOIRES DE DIAGNOSTIC MAGHREBINS-LDM | 13 | Amlodipine |
| MIBRAL 10 mg | LABORATOIRES DE DIAGNOSTIC MAGHREBINS-LDM | 13 | Amlodipine bésilate |

Reserve opened: KOPROFEN 2.5 % (LABORATOIRES DE DIAGNOSTIC MAGHREBINS-LDM, 6 pages, gel, DCI: Kétoprofene).

Documents opened on 2026-11-10 (docs/evidence/anpp_sample_2026-11-10.txt): DOLIPRANE (propharmal-spa, 7 pages), ASPIRINE (biopharm-spa, 17 pages; same document as ASPIRINE CARDIO above) and MAXILASE (propharmal-spa, 5 pages).

## 5. Observations

- Document structure varies. Some titles read "ANNEXE I RESUME DES CARACTERISTIQUES DU PRODUIT", others only "RESUME DES CARACTERISTIQUES DU PRODUIT" or have the title in the first line with the product name. Some documents have sections 1.1 and 1.2, others go from "1. DENOMINATION" to "2. COMPOSITION". Case and accents differ. This is based on the first lines of 18 documents only.
- Source text is kept as is: ASPIRINE CARDIO contains "CARACTERUSTIQUE" in its title (typo present in the document).
- One substance is written in several ways. Amlodipine appears as "Amlodipine", "Amlodipine bésilate" and "Amlodipine sous forme de bésilate d'amlodipine" in ANPP, and in other forms in the ministry file. Bisoprolol appears as "Fumarate de bisoprolol" in ANPP and as "BISOPROLOL FUMARATE" in the ministry file. ANPP writes "Paracétamol" with an accent, the ministry file "PARACETAMOL".
- The ministry file and ANPP both contain MIBRAL 5MG and 10MG and ASPIRINE CARDIO 100MG. The ministry file has no posology or contraindications, so a comparison would cover name, strength and form only.
- No scanned PDF was seen among the documents opened, so none is available from ANPP for the OCR test.
- 3 of the 10 pilot drugs returned 0 results. We do not know why (site coverage, query form or another cause), and we do not interpret it.

## 6. Open points

- Automation question (answered): the three-case rule received from the teacher via M1 (reply dated 2026-11-14, as relayed by M1) covers it. ANPP is classed as case 3 (conditions unclear: manual, minimal, study only); this is M2's reading, not a teacher confirmation.
- Teacher (via M1): is ANPP the official validating source meant? Is a 10-drug pilot acceptable for the requirement "3 sources including 1 official"?
- M1: decide what to do with the 3 pilot drugs not found. Both reserves were tested: azithromycine not found, ketoprofene found.
- Collection limit used: 2 to 3 documents per drug was the intended ceiling. It was exceeded for paracetamol (5), metronidazole (4) and amlodipine (4 results, 2 already counted), because the result lists were short. M1 to confirm this is acceptable.
- The PDFs are kept outside Git. Manifest rows are committed once M1 publishes the ingest_manual format.