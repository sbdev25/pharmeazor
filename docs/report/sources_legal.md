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

**Ministry nomenclature.** robots.txt was empty on both hosts (2026-11-09) and no terms page was found. The teacher's project file said the list page forbids robots; our own check did not confirm it. Case 3. The file used is the national nomenclature at 31 August 2026, downloaded by hand on 2026-11-18 (5425 rows in the main sheet; provenance in data/raw/nomenclature/PROVENANCE.txt). The robots.txt and terms evidence dates from 2026-11-09 and was not repeated on the download date. The table derived from it is used for name normalization only; it contains no posology, indications or side effects. The file also has two more sheets (not renewed, withdrawn products) that are not parsed yet.

**ANSM Thésaurus.** robots.txt allows everything. The legal notice, as we read it on 2026-11-10 (screenshot ansm_legal_2026-11-10.png), does not restrict automated access; it sets reuse conditions: no alteration, meaning not distorted, source and date of last update stated. That makes it case 2. We still downloaded the one PDF by hand (version of 15 September 2023, 263 pages). An ANSM LinkedIn post (https://www.linkedin.com/posts/th%C3%A9saurus-des-interactions-m%C3%A9dicamenteuses-share-7491513178405707776-6KFb/; post date not read, about 2026-08-07 judging by the post ID) says this is the last version. We have not verified this on ansm.sante.fr. The teacher accepted its use if the version date stays visible.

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

The collection stayed small and manual as case 3 requires. It exceeded our own target of 2-3 documents per drug for paracetamol, metronidazole and amlodipine, because the result lists were short.
Brand names used in some of the queries came from the superseded 560-row list; the DCI queries and the 17 documents are not affected.

## 6. Limits and open questions

- Our readings are based on the evidence of 2026-11-09, 2026-11-10 and 2026-11-15. Conditions can change.
- The case for dzair-pharma (1), ANSM (2) and EMA (3) are our own readings of the evidence, to be confirmed.
- Questions for the teacher, not yet answered:
  1. May we automate a limited, polite collection from ANPP, and is ANPP the official source he meant?
  2. May we reuse the national nomenclature list downloaded by hand?
  3. MEDAlgérie: may we register for a sample, or stay without one?
  4. dzair-pharma: drop it, or ask the publisher for written permission?
  5. Is a pilot of 10 drugs acceptable for the requirement "3 sources including 1 official"?
  6. What do the nomenclature columns LISTE, P1, P2, TYPE, STATUT and the sheets of not renewed and withdrawn products mean, and how should we treat them?

The Pharm'Net question is closed: the teacher's three-case rule of 2026-11-14 answers it (case 3).

## 7. Rules for the system

- Every document keeps its source, URL, collection date and authority level.
- Information without a source is never displayed.
- Any answer built on the ANSM Thésaurus shows the version date (September 2023) and does not present it as current.
- The original wording of source texts is kept; we never alter it.
- Lower-trust sources are always flagged as such. Nothing is republished.